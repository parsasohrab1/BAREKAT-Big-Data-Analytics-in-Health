"""Run multi-modal integration evaluation on public MIMIC-III Demo data."""

from __future__ import annotations

import json
import os
import statistics
import time
import urllib.request
from pathlib import Path
from typing import Any

from sqlalchemy import text

from barekat.config.settings import get_settings
from barekat.evaluate_public.dicom_eval import persist_dicom_metadata_only
from barekat.evaluate_public.interop_fixtures import write_interop_bundle
from barekat.evaluate_public.mimic_convert import convert_mimic_demo
from barekat.etl.pipeline import ETLPipeline
from barekat.ingestion.hl7_normalizer import normalize_hl7
from barekat.interop.fhir.parser import FHIRParser
from barekat.interop.fhir.normalizer import map_to_raw_records
from barekat.services.fhir_sync import persist_raw_records
from barekat.storage.database import engine


MIMIC_FILES = ("PATIENTS.csv", "ADMISSIONS.csv", "DIAGNOSES_ICD.csv", "LABEVENTS.csv")
MIMIC_BASE = "https://physionet.org/files/mimiciii-demo/1.4/"


def _download_mimic(mimic_dir: Path) -> None:
    mimic_dir.mkdir(parents=True, exist_ok=True)
    for name in MIMIC_FILES:
        dest = mimic_dir / name
        if dest.exists() and dest.stat().st_size > 100:
            continue
        urllib.request.urlretrieve(f"{MIMIC_BASE}{name}", dest)


def _reset_database() -> None:
    with engine.begin() as conn:
        for table in (
            "raw.lab_results", "raw.medications", "raw.diagnoses", "raw.admissions",
            "raw.patients", "raw.dicom_studies", "analytics.admission_summary",
        ):
            try:
                conn.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
            except Exception:
                pass


def _configure_env(work_dir: Path) -> None:
    raw = work_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    os.environ["BAREKAT_ENV"] = "test"
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    os.environ.setdefault("POSTGRES_PORT", "5432")
    os.environ.setdefault("POSTGRES_USER", "barekat")
    os.environ.setdefault("POSTGRES_PASSWORD", "barekat_secret")
    os.environ.setdefault("POSTGRES_DB", "barekat_health")
    os.environ["DATA_RAW_PATH"] = str(raw)
    os.environ["DATA_MODELS_PATH"] = str(work_dir / "models")
    os.environ["JWT_SECRET"] = "eval-jwt-secret"
    os.environ["LAKE_ENABLED"] = "false"
    get_settings.cache_clear()


def _count_warehouse_rows() -> dict[str, int]:
    tables = ("patients", "admissions", "diagnoses", "lab_results", "dicom_studies")
    counts: dict[str, int] = {}
    with engine.connect() as conn:
        for t in tables:
            schema = "raw"
            row = conn.execute(text(f"SELECT COUNT(*) AS n FROM {schema}.{t}")).mappings().first()
            counts[t] = int(row["n"]) if row else 0
    return counts


def _cross_modal_link_metrics() -> dict[str, float]:
    """Fraction of patients with CSV admission + HL7-parseable ID + DICOM row."""
    with engine.connect() as conn:
        row = conn.execute(text("""
            WITH p AS (
                SELECT DISTINCT patient_id FROM raw.patients
            ),
            a AS (
                SELECT DISTINCT patient_id FROM raw.admissions
            ),
            d AS (
                SELECT DISTINCT patient_id FROM raw.dicom_studies WHERE patient_id IS NOT NULL
            )
            SELECT
                (SELECT COUNT(*) FROM p) AS patients,
                (SELECT COUNT(*) FROM a) AS with_admissions,
                (SELECT COUNT(*) FROM (
                    SELECT p.patient_id FROM p
                    INNER JOIN a ON p.patient_id = a.patient_id
                    INNER JOIN d ON p.patient_id = d.patient_id
                ) x) AS triple_linked
        """)).mappings().first()
    patients = max(int(row["patients"]), 1)
    triple = int(row["triple_linked"])
    with_adm = int(row["with_admissions"])
    return {
        "patients_in_warehouse": patients,
        "patients_with_admissions": with_adm,
        "patients_csv_admission_dicom": triple,
        "cross_modal_link_rate": round(triple / patients, 4),
        "admission_coverage_rate": round(with_adm / patients, 4),
    }


def _hl7_parse_rate(hl7_messages: list[dict[str, Any]]) -> dict[str, Any]:
    ok = 0
    matched = 0
    for item in hl7_messages:
        try:
            event = normalize_hl7(item["message"])
            ok += 1
            if event.get("patient_id") == item.get("patient_id"):
                matched += 1
        except ValueError:
            continue
    n = max(len(hl7_messages), 1)
    return {
        "hl7_messages": len(hl7_messages),
        "hl7_parse_success": ok,
        "hl7_parse_success_rate": round(ok / n, 4),
        "hl7_patient_id_match_rate": round(matched / n, 4),
    }


def _fhir_ingest_metrics(bundle: dict[str, Any], *, persist: bool) -> dict[str, Any]:
    parser = FHIRParser()
    t0 = time.perf_counter()
    parsed = parser.parse(bundle)
    events = map_to_raw_records(parsed)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    persisted = persist_raw_records(events) if persist else 0
    return {
        "fhir_resources_parsed": len(parsed),
        "fhir_raw_rows_mapped": sum(len(v) for v in events.values()),
        "fhir_persisted_rows": persisted,
        "fhir_map_latency_ms": round(elapsed_ms, 2),
        "fhir_tables": {k: len(v) for k, v in events.items()},
    }


def _warehouse_query_latency_ms(n_calls: int = 30) -> dict[str, float]:
    latencies: list[float] = []
    sql = text("""
        SELECT p.patient_id, COUNT(a.admission_id) AS n_adm
        FROM raw.patients p
        LEFT JOIN raw.admissions a ON p.patient_id = a.patient_id
        GROUP BY p.patient_id
        LIMIT 50
    """)
    with engine.connect() as conn:
        for _ in range(n_calls):
            t0 = time.perf_counter()
            conn.execute(sql).mappings().all()
            latencies.append((time.perf_counter() - t0) * 1000)
    latencies.sort()
    return {
        "warehouse_join_p50_ms": round(latencies[len(latencies) // 2], 2),
        "warehouse_join_p95_ms": round(latencies[max(int(len(latencies) * 0.95) - 1, 0)], 2),
        "warehouse_query_samples": len(latencies),
    }


def _api_latency_ms(n_calls: int = 20) -> dict[str, float]:
    try:
        from fastapi.testclient import TestClient

        from barekat.api.main import app
    except ImportError as exc:
        return {
            "api_login_ok": 0.0,
            "api_patients_p50_ms": -1.0,
            "api_patients_p95_ms": -1.0,
            "api_skipped": str(exc),
        }

    latencies: list[float] = []
    try:
        client_ctx = TestClient(app)
    except Exception as exc:
        return {
            "api_login_ok": 0.0,
            "api_patients_p50_ms": -1.0,
            "api_patients_p95_ms": -1.0,
            "api_skipped": str(exc),
        }

    with client_ctx as client:
        login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        if login.status_code != 200:
            return {"api_login_ok": 0.0, "api_patients_p50_ms": -1.0, "api_patients_p95_ms": -1.0}
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        for _ in range(n_calls):
            t0 = time.perf_counter()
            resp = client.get("/api/v1/patients?limit=50", headers=headers)
            if resp.status_code == 200:
                latencies.append((time.perf_counter() - t0) * 1000)
    if not latencies:
        return {"api_login_ok": 1.0, "api_patients_p50_ms": -1.0, "api_patients_p95_ms": -1.0}
    latencies.sort()
    p50 = latencies[len(latencies) // 2]
    p95 = latencies[max(int(len(latencies) * 0.95) - 1, 0)]
    return {
        "api_login_ok": 1.0,
        "api_patients_p50_ms": round(p50, 2),
        "api_patients_p95_ms": round(p95, 2),
        "api_samples": len(latencies),
    }


def run_public_evaluation(
    work_dir: Path | None = None,
    *,
    output_json: Path | None = None,
    skip_download: bool = False,
) -> dict[str, Any]:
    """One-shot public integration evaluation; writes results.json."""
    work_dir = work_dir or Path("evaluation/public_run")
    work_dir.mkdir(parents=True, exist_ok=True)
    mimic_dir = work_dir / "mimic_demo"
    if not skip_download:
        _download_mimic(mimic_dir)

    _configure_env(work_dir)
    from scripts.apply_init_sql import apply_init_sql

    apply_init_sql()

    raw_dir = work_dir / "raw"
    mimic_counts = convert_mimic_demo(mimic_dir, raw_dir, max_admissions=80)
    interop_counts = write_interop_bundle(work_dir, raw_dir)
    hl7_messages = json.loads((work_dir / "interop" / "hl7_messages.json").read_text(encoding="utf-8"))
    fhir_bundle = json.loads((work_dir / "interop" / "fhir_bundle.json").read_text(encoding="utf-8"))

    _reset_database()

    # Baseline 1: CSV-only ETL (no FHIR/DICOM ingest)
    t_csv = time.perf_counter()
    etl_csv = ETLPipeline().run(mode="full", skip_validation=True)
    csv_elapsed = time.perf_counter() - t_csv
    csv_rows = _count_warehouse_rows()
    csv_links = _cross_modal_link_metrics()

    baseline_csv_only = {
        "label": "csv_etl_only",
        "etl_elapsed_sec": round(csv_elapsed, 3),
        "warehouse_rows": csv_rows,
        "cross_modal_link_rate": csv_links["cross_modal_link_rate"],
        "modalities_in_warehouse": 1 if csv_rows.get("dicom_studies", 0) == 0 else 2,
    }

    # Baseline 2: FHIR parsed but not persisted (silo — no warehouse merge)
    fhir_silo = _fhir_ingest_metrics(fhir_bundle, persist=False)

    _reset_database()
    ETLPipeline().run(mode="full", skip_validation=True)

    # Integrated: CSV ETL + FHIR persist + DICOM metadata + HL7 parse audit
    t_int = time.perf_counter()
    fhir_integrated = _fhir_ingest_metrics(fhir_bundle, persist=True)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE raw.dicom_studies CASCADE"))
    dicom_n = persist_dicom_metadata_only(work_dir / "interop" / "dicom")
    hl7_metrics = _hl7_parse_rate(hl7_messages)
    integrated_elapsed = time.perf_counter() - t_int

    warehouse = _count_warehouse_rows()
    links = _cross_modal_link_metrics()
    try:
        api_lat = _api_latency_ms()
    except Exception as exc:
        api_lat = {
            "api_login_ok": 0.0,
            "api_patients_p50_ms": -1.0,
            "api_patients_p95_ms": -1.0,
            "api_skipped": str(exc),
        }
    wh_lat = _warehouse_query_latency_ms()

    integrated = {
        "label": "integrated_csv_fhir_dicom_hl7",
        "pipeline_elapsed_sec": round(integrated_elapsed, 3),
        "warehouse_rows": warehouse,
        "dicom_metadata_indexed": dicom_n,
        "fhir": fhir_integrated,
        "hl7": hl7_metrics,
        "cross_modal": links,
        "api": api_lat,
        "warehouse_query_latency": wh_lat,
    }

    results: dict[str, Any] = {
        "package": "barekat",
        "maturity_level": 5,
        "evaluated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "public_data": {
            "mimic_iii_demo": {
                "source": "PhysioNet MIMIC-III Clinical Database Demo v1.4",
                "url": "https://physionet.org/content/mimiciii-demo/1.4/",
                "licence": "PhysioNet Credentialed Health Data License 1.5.0 (demo subset; open download)",
                "accessed": time.strftime("%Y-%m-%d"),
            },
            "interop_fixtures": {
                "note": "HL7 v2 ADT and FHIR R4 Bundle generated to align with demo patient/admission IDs; DICOM headers use matching PatientID tags.",
                **interop_counts,
            },
            "mimic_converted_rows": mimic_counts,
        },
        "baselines": {
            "csv_only": baseline_csv_only,
            "fhir_parse_no_persist": {
                "label": "fhir_silo_no_warehouse_merge",
                **fhir_silo,
                "cross_modal_link_rate": 0.0,
            },
        },
        "integrated": integrated,
        "primary_metrics": {
            "cross_modal_link_rate_integrated": links["cross_modal_link_rate"],
            "cross_modal_link_rate_csv_only": baseline_csv_only["cross_modal_link_rate"],
            "link_rate_gain_vs_csv_only": round(
                links["cross_modal_link_rate"] - baseline_csv_only["cross_modal_link_rate"], 4
            ),
            "fhir_persisted_rows": fhir_integrated["fhir_persisted_rows"],
            "dicom_studies_indexed": dicom_n,
            "hl7_parse_success_rate": hl7_metrics["hl7_parse_success_rate"],
            "api_patients_p95_ms": api_lat["api_patients_p95_ms"],
            "warehouse_join_p95_ms": wh_lat["warehouse_join_p95_ms"],
        },
        "reproduce": "bash scripts/evaluate_public_integration.sh",
    }

    out = output_json or work_dir / "results.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    results["results_path"] = str(out.resolve())
    return results