"""DICOM metadata persistence without MinIO (evaluation mode)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import text

from barekat.imaging.metadata import extract_metadata
from barekat.storage.database import engine


def persist_dicom_metadata_only(directory: Path, *, pacs_source: str = "mimic_demo_eval") -> int:
    count = 0
    sql = text("""
        INSERT INTO raw.dicom_studies (
            study_uid, series_uid, patient_id, modality, study_date, body_part,
            study_description, instance_count, storage_path, thumbnail_path, pacs_source
        ) VALUES (
            :study_uid, :series_uid, :patient_id, :modality, :study_date, :body_part,
            :study_description, 1, :storage_path, :thumbnail_path, :pacs_source
        )
        ON CONFLICT (study_uid) DO UPDATE SET
            patient_id = EXCLUDED.patient_id,
            instance_count = raw.dicom_studies.instance_count + 1,
            retrieved_at = NOW()
    """)
    with engine.begin() as conn:
        for path in sorted(directory.rglob("*.dcm")):
            meta = extract_metadata(path)
            if not meta.study_uid:
                continue
            conn.execute(sql, {
                "study_uid": meta.study_uid,
                "series_uid": meta.series_uid or None,
                "patient_id": meta.patient_id or None,
                "modality": meta.modality or None,
                "study_date": _parse_study_date(meta.study_date),
                "body_part": meta.body_part or None,
                "study_description": meta.study_description or None,
                "storage_path": str(path),
                "thumbnail_path": None,
                "pacs_source": pacs_source,
            })
            count += 1
    return count


def _parse_study_date(value: str) -> str | None:
    if not value or len(value) < 8:
        return None
    return f"{value[:4]}-{value[4:6]}-{value[6:8]}"