# BRS – Business Requirements Specification (BAREKAT Big Data Analytics in Health)

Derived from the README and the abstract submitted for the HEALTHINFO conference; it states the business need behind `docs/SRS.md`.

## 1. Business problem
Hospitals produce data in separate systems: electronic health records, laboratory results, medical images and real-time clinical events. Turning these data into decisions is slowed down by fragmented formats, privacy rules and the effort of deploying machine learning in clinical operation.

## 2. Business objectives
| ID | Objective |
|----|-----------|
| BO-1 | Bring CSV, HL7 v2, FHIR R4 and DICOM data into one governed data lake and analytical warehouse |
| BO-2 | Keep a validated, repeatable ETL with schema checks and an audit trail |
| BO-3 | Give clinicians and managers dashboards and reports (readmission, length of stay, laboratory and imaging indicators) |
| BO-4 | Protect patient privacy: de-identification, role-based access, audit and encryption |
| BO-5 | Offer explainable predictions (for example readmission risk) with their validation and drift monitoring |

## 3. Stakeholders
Hospital management and quality teams, clinicians, data engineers, information security and privacy officers.

## 4. Scope
In scope: batch and streaming ingestion, data lake (Bronze, Silver, Gold), warehouse, dashboards, alerts, report generation, explainable models. Out of scope (README): genomic data and wearable devices; regulatory approval as a medical device.

## 5. Constraints and assumptions
- Real patient data are not part of the repository; tests use synthetic records generated in the tests.
- Any clinical use needs ethics approval and a data-use agreement.
- A patent attorney must review before method details are published.

## 6. Success measures (to be measured on hospital data)
Share of source records ingested without manual correction, ETL latency, data-quality rule failures per load, model discrimination and calibration on a temporal hold-out, privacy audit findings.
