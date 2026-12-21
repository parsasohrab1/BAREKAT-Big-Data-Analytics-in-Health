"""HL7, FHIR, and DICOM fixtures aligned to MIMIC-derived BAREKAT IDs."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from barekat.imaging.synthetic import create_sample_dicom


def build_hl7_messages(admissions_csv: Path) -> list[dict[str, Any]]:
    adm = pd.read_csv(admissions_csv)
    messages = []
    for _, row in adm.iterrows():
        pid = row["Patient_ID"]
        aid = row["Admission_ID"]
        ts = pd.to_datetime(row["Admission_Date"]).strftime("%Y%m%d%H%M%S")
        hl7 = (
            f"MSH|^~\\&|MIMIC_DEMO|DEMO|BAREKAT|EVAL|{ts}||ADT^A01|MSG-{aid}|P|2.5\n"
            f"PID|1||{pid}^^^DEMO||DEMO^PATIENT\n"
            f"PV1|1|I|{row.get('Department', 'MED')}|{row.get('Admission_Type', 'EMER')}|||"
            f"||||||||||||||||||||||||||||||||||{aid}\n"
        )
        messages.append({"patient_id": pid, "admission_id": aid, "message": hl7})
    return messages


def build_fhir_bundle(patients_csv: Path, admissions_csv: Path, diagnoses_csv: Path, labs_csv: Path) -> dict[str, Any]:
    patients = pd.read_csv(patients_csv)
    admissions = pd.read_csv(admissions_csv)
    diagnoses = pd.read_csv(diagnoses_csv)
    labs = pd.read_csv(labs_csv)

    entries: list[dict[str, Any]] = []
    for _, p in patients.iterrows():
        fhir_pid = p["Patient_ID"].replace("PT", "mimic-")
        entries.append({
            "resource": {
                "resourceType": "Patient",
                "id": fhir_pid,
                "gender": "male" if p["Gender"] == "M" else "female",
                "birthDate": "1950-01-01",
            },
        })

    for _, a in admissions.iterrows():
        fhir_pid = a["Patient_ID"].replace("PT", "mimic-")
        enc_id = a["Admission_ID"].replace("AD", "enc-")
        start = pd.to_datetime(a["Admission_Date"]).strftime("%Y-%m-%dT%H:%M:%SZ")
        end = pd.to_datetime(a["Discharge_Date"]).strftime("%Y-%m-%dT%H:%M:%SZ")
        entries.append({
            "resource": {
                "resourceType": "Encounter",
                "id": enc_id,
                "status": "finished",
                "class": {"code": "IMP", "display": str(a.get("Department", "Inpatient"))},
                "subject": {"reference": f"Patient/{fhir_pid}"},
                "period": {"start": start, "end": end},
            },
        })

    for _, d in diagnoses.head(200).iterrows():
        enc_id = d["Admission_ID"].replace("AD", "enc-")
        entries.append({
            "resource": {
                "resourceType": "Condition",
                "id": d["Diagnosis_ID"].lower(),
                "code": {"coding": [{"system": "ICD-9", "code": str(d["ICD_Code"])}]},
                "subject": {"reference": f"Patient/{d['Admission_ID'][:8]}"},
                "encounter": {"reference": f"Encounter/{enc_id}"},
                "clinicalStatus": {"coding": [{"code": "active"}]},
            },
        })

    for _, lab in labs.head(150).iterrows():
        enc_id = lab["Admission_ID"].replace("AD", "enc-")
        entries.append({
            "resource": {
                "resourceType": "Observation",
                "id": lab["Lab_ID"].lower(),
                "status": "final",
                "code": {"text": str(lab["Test_Name"])},
                "subject": {"reference": f"Patient/mimic-{lab['Admission_ID'][2:7]}"},
                "encounter": {"reference": f"Encounter/{enc_id}"},
                "effectiveDateTime": pd.to_datetime(lab["Test_Date"]).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "valueQuantity": {"value": float(lab["Result_Value"]), "unit": str(lab.get("Unit", ""))},
            },
        })

    return {"resourceType": "Bundle", "type": "collection", "entry": entries}


def build_dicom_studies(patients_csv: Path, output_dir: Path, *, max_studies: int = 40) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    for old in output_dir.glob("*.dcm"):
        old.unlink()
    patients = pd.read_csv(patients_csv).head(max_studies)
    paths: list[Path] = []
    modalities = [("CR", "CHEST"), ("CT", "HEAD"), ("MR", "SPINE"), ("DX", "CHEST")]
    for i, row in patients.iterrows():
        mod, body = modalities[i % len(modalities)]
        path = create_sample_dicom(
            output_dir,
            patient_id=row["Patient_ID"],
            modality=mod,
            body_part=body,
            description=f"MIMIC demo imaging {row['Patient_ID']}",
        )
        paths.append(path)
    return paths


def write_interop_bundle(work_dir: Path, raw_dir: Path) -> dict[str, int]:
    hl7 = build_hl7_messages(raw_dir / "admissions.csv")
    fhir = build_fhir_bundle(
        raw_dir / "patients.csv",
        raw_dir / "admissions.csv",
        raw_dir / "diagnoses.csv",
        raw_dir / "lab_results.csv",
    )
    interop = work_dir / "interop"
    interop.mkdir(parents=True, exist_ok=True)
    (interop / "hl7_messages.json").write_text(json.dumps(hl7, indent=2), encoding="utf-8")
    (interop / "fhir_bundle.json").write_text(json.dumps(fhir), encoding="utf-8")
    dicom_paths = build_dicom_studies(raw_dir / "patients.csv", interop / "dicom")
    return {
        "hl7_messages": len(hl7),
        "fhir_bundle_entries": len(fhir.get("entry", [])),
        "dicom_instances": len(dicom_paths),
    }