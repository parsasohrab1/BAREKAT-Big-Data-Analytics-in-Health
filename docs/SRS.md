# SRS – Software Requirements Specification (BAREKAT Big Data Analytics in Health)

Reconstructed from the repository code and tests (module names are the evidence for each requirement).

| ID | Requirement | Module / test |
|----|-------------|---------------|
| FR-01 | Ingest CSV, HL7 v2, FHIR R4 and DICOM data | `src/barekat` ETL; `tests/test_etl.py`, `test_fhir_normalizer.py`, `test_fhir_interop.py` |
| FR-02 | Store raw, cleaned and curated data in a Bronze/Silver/Gold data lake on object storage | `tests/test_data_lake.py` |
| FR-03 | Incremental ETL with schema validation and fixes for known defects | `tests/test_etl.py`, `test_etl_fixes.py` |
| FR-04 | De-identify patient data | `tests/test_anonymizer.py` |
| FR-05 | Authenticate users and hash passwords | `tests/test_auth_db.py` |
| FR-06 | Raise clinical and operational alerts and send notifications | `tests/test_alerts.py`, `test_reports_notifications.py` |
| FR-07 | Produce reports and imaging thumbnails | `tests/test_reports_notifications.py`, `test_imaging_thumbnail.py` |
| FR-08 | Explain predictions after training | `tests/test_explainability.py` |
| FR-09 | Compliance checks | `tests/test_compliance.py` |
| NFR-01 | Observability (metrics and structured logs) | `tests/test_observability.py` |
| NFR-02 | Deployment with Docker Compose profiles (dev, staging, prod, secure, observability) | `docker-compose*.yml` |

Out of scope: genomic data and wearables (README roadmap), diagnosis or treatment decisions.
Acceptance: `pytest tests --ignore=tests/integration` passes with PostgreSQL available (see `docs/TRL.md`).
