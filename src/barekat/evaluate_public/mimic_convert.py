"""Convert PhysioNet MIMIC-III Demo CSVs into BAREKAT raw CSV layout."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd


def barekat_patient_id(subject_id: int | str) -> str:
    return f"PT{int(subject_id):05d}"


def barekat_admission_id(hadm_id: int | str) -> str:
    return f"AD{int(hadm_id):08d}"


def convert_mimic_demo(mimic_dir: Path, out_dir: Path, *, max_admissions: int = 80) -> dict[str, int]:
    """Map MIMIC-III Demo tables to BAREKAT ingestion CSV files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    def _read(name: str, **kwargs) -> pd.DataFrame:
        df = pd.read_csv(mimic_dir / name, **kwargs)
        df.columns = [c.upper() for c in df.columns]
        return df

    patients = _read("PATIENTS.csv")
    admissions = _read("ADMISSIONS.csv")
    diagnoses = _read("DIAGNOSES_ICD.csv")
    labs = _read("LABEVENTS.csv", nrows=50000)

    admissions = admissions.head(max_admissions)
    subject_ids = set(admissions["SUBJECT_ID"].astype(int))
    hadm_ids = set(admissions["HADM_ID"].astype(int))

    patients = patients[patients["SUBJECT_ID"].isin(subject_ids)].copy()

    def age_at_admit(row):
        # MIMIC Demo shifts dates for de-identification; use a stable band instead of calendar age.
        sid = int(row["SUBJECT_ID"])
        return 30 + (sid % 55)

    admit_first = admissions.sort_values("ADMITTIME").groupby("SUBJECT_ID").first().reset_index()
    merged = patients.merge(admit_first[["SUBJECT_ID", "ADMITTIME"]], on="SUBJECT_ID", how="left")

    pt_out = pd.DataFrame({
        "Patient_ID": merged["SUBJECT_ID"].map(barekat_patient_id),
        "Age": merged.apply(age_at_admit, axis=1).fillna(50).astype(int),
        "Gender": merged["GENDER"].map({"M": "M", "F": "F"}).fillna("U"),
        "Blood_Type": "UNK",
        "BMI": 25.0,
        "Smoking_Status": "Unknown",
        "Diabetes": 0,
        "Hypertension": 0,
    })

    adm_out = pd.DataFrame({
        "Admission_ID": admissions["HADM_ID"].map(barekat_admission_id),
        "Patient_ID": admissions["SUBJECT_ID"].map(barekat_patient_id),
        "Admission_Date": pd.to_datetime(admissions["ADMITTIME"], errors="coerce"),
        "Discharge_Date": pd.to_datetime(admissions["DISCHTIME"], errors="coerce"),
        "Department": admissions["ADMISSION_LOCATION"].fillna("UNKNOWN"),
        "Admission_Type": admissions["ADMISSION_TYPE"].fillna("UNKNOWN"),
        "Length_of_Stay": (
            pd.to_datetime(admissions["DISCHTIME"], errors="coerce")
            - pd.to_datetime(admissions["ADMITTIME"], errors="coerce")
        ).dt.days.fillna(1).clip(lower=1).astype(int),
        "ICU_Required": 0,
        "Readmission_Flag": 0,
    })

    diag_sub = diagnoses[diagnoses["HADM_ID"].isin(hadm_ids)].copy()
    diag_sub = diag_sub.drop_duplicates(subset=["HADM_ID", "ICD9_CODE"]).head(500)
    dg_out = pd.DataFrame({
        "Diagnosis_ID": [f"DG{i:06d}" for i in range(len(diag_sub))],
        "Admission_ID": diag_sub["HADM_ID"].map(barekat_admission_id),
        "ICD_Code": diag_sub["ICD9_CODE"].astype(str),
        "Diagnosis_Description": "MIMIC-III Demo ICD-9",
        "Primary_Diagnosis": diag_sub["SEQ_NUM"].eq(1),
    })

    lab_sub = labs[labs["HADM_ID"].isin(hadm_ids)].copy()
    lab_sub = lab_sub.dropna(subset=["VALUENUM"]).head(800)
    lb_out = pd.DataFrame({
        "Lab_ID": [f"LB{i:06d}" for i in range(len(lab_sub))],
        "Admission_ID": lab_sub["HADM_ID"].map(barekat_admission_id),
        "Test_Name": lab_sub["ITEMID"].astype(str),
        "Result_Value": lab_sub["VALUENUM"].astype(float),
        "Unit": lab_sub["VALUEUOM"].fillna(""),
        "Test_Date": pd.to_datetime(lab_sub["CHARTTIME"], errors="coerce"),
        "Abnormal_Flag": lab_sub["FLAG"].notna().astype(int),
    })

    pt_out.to_csv(out_dir / "patients.csv", index=False)
    adm_out.to_csv(out_dir / "admissions.csv", index=False)
    dg_out.to_csv(out_dir / "diagnoses.csv", index=False)
    lb_out.to_csv(out_dir / "lab_results.csv", index=False)

    return {
        "patients": len(pt_out),
        "admissions": len(adm_out),
        "diagnoses": len(dg_out),
        "lab_results": len(lb_out),
        "mimic_source": "PhysioNet MIMIC-III Clinical Database Demo v1.4",
    }