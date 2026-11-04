# An Integrated Health Informatics Platform for Heterogeneous Clinical Data Integration and Big Data Analytics: Architecture and an Evidence Audit of Its Claims
Mohammad Parsa Sohrabi · Parsa International Group, Istanbul, Türkiye · Petro Pala Toos · oil.ms.sohrabi@gmail.com


## Abstract
Hospitals produce data in separate systems (electronic health records, laboratory results, medical images and real-time event streams), and turning them into decisions is slowed by fragmented formats, privacy rules and the effort of deploying machine learning. We describe an open, modular health informatics platform that ingests CSV, HL7 v2, FHIR R4 and DICOM data into a Bronze, Silver and Gold data lake and a PostgreSQL warehouse, runs incremental ETL with schema validation and an audit log, streams clinical events through Kafka to an alert processor, and provides versioned models for readmission, length of stay, mortality and sepsis, note-based ICD extraction and vital-sign monitoring, with calibration, drift monitoring and SHAP explanations. Privacy and security functions include JWT authentication, role-based access, multi-factor authentication, encryption of identifiers, anonymization, consent and retention management, and multi-tenancy with quotas. The system is containerised with Prometheus, Grafana and Loki. Because a platform paper is easily read as proof that every listed function works, we audited the claims against the code. The repository has about 10,900 lines of Python in 17 packages and 63 collected unit tests. We mapped each claim to its modules and to the tests that exercise it. On a clean machine, 61 of 64 tests passed at the first run; after pinning an incompatible password-hashing library 62 passed, and one test that needs a trained readmission model in the database still failed even with PostgreSQL running. The nine integration tests need the object store, and with only PostgreSQL available one passed, one failed and seven could not start. All test data are synthetic. Of 14 claims, 5 are covered by direct unit tests, 7 are covered only in part, and 2 (note-based ICD extraction, and the Delta and Iceberg table formats) have no test. No test trains or runs the readmission, length-of-stay or mortality models. No throughput, latency, model-performance or privacy-audit measurement exists. The platform is at technology readiness level 4 for its components; an integrated demonstration on hospital data is the next step.

Keywords: health informatics; FHIR; HL7; MLOps; data lake; software evidence audit


## 1. Introduction
Health data are held in many systems, in many formats, and under strict privacy rules. Standards such as HL7 v2 messages (Health Level Seven International), the FHIR resource model (Bender and Sartipi, 2013) and DICOM images (Pianykh, 2012) make exchange possible, and data-lake designs separate raw, cleaned and curated layers (Armbrust et al., 2020). Machine-learning models for readmission, length of stay and sepsis are widely studied, but their deployment needs versioning, monitoring and explanation (Sculley et al., 2015; Lundberg and Lee, 2017).

This paper describes a platform that combines these parts and makes two contributions. The first is a description of the architecture and of the design decisions behind it. The second is an audit: for each function listed in the platform's abstract we state which code implements it, which unit tests exercise it, and which statements remain without evidence. We think such an audit should accompany a platform paper, because the list of functions in an abstract is not a list of results.


## 2. Platform
Data ingestion. Loaders and parsers for CSV, HL7 v2 messages, FHIR R4 resources and DICOM objects feed an incremental ETL with schema validation and an audit table. A lake writer lands raw data in a Bronze layer on an S3-compatible object store, with Silver and Gold layers for cleaned and curated tables; the table format is configurable (Delta, Iceberg or plain Parquet). A PostgreSQL warehouse holds the analytical schema, and numbered SQL migrations create it.

Streaming. A Faust application reads events from Kafka, a processor turns vital-sign and condition events into alerts (for example a high heart rate or a sepsis condition), and a Redis bridge delivers them to dashboards. Notifications by e-mail and SMS and report generation are separate services.

Models. The machine-learning package contains readmission and length-of-stay models, a mortality and sepsis early-warning model, a clinical-note classifier for ICD codes, a vital-sign monitor, calibration and regression metrics, department-specific risk thresholds, a model registry in the database and SHAP-based explanations. A drift module computes the population stability index and exports drift metrics.

Privacy and security. JWT authentication, role-based access control, multi-factor authentication, encryption of identifiers at rest, anonymization, a compliance summary (HIPAA, GDPR and Iranian requirements), retention management and an audit log are implemented as separate modules. Multi-tenancy isolates data by tenant and tracks quotas. Interoperability profiles cover US Core, the International Patient Summary, Epic and HAPI test servers and the Iranian SEPAS profile.

Operations. Docker Compose files describe development, staging, production, secure and observability deployments. Prometheus, Grafana, Loki, Promtail and Alertmanager are configured in the repository.


## 3. Audit method
We took the claims from the abstract submitted for the conference and counted them as 14 functions (Table 2). For each we searched the source tree and the test tree for the modules and tests that implement and exercise it, and read the tests to see what they assert. A claim was called 'covered' when a unit test exercises the implementing code and asserts its behaviour, 'partial' when the tests cover only a part of the claim (for example the helper functions but not the service), and 'not tested' when no unit test touches it. The test suite was run on a Linux machine with Python 3.13 without the full container stack, and again with a local PostgreSQL 16 server. Counts of lines are of Python files in the source tree.


## 4. Results
Size. The source tree has 10,947 lines of Python (Table 1). The API and the machine-learning package are the largest parts.

| Package | Lines of Python |
|---|---|
| api | 2,052 |
| ml | 1,878 |
| interop | 765 |
| lake | 759 |
| privacy | 714 |
| services | 702 |
| etl | 669 |
| imaging | 652 |
| security | 578 |
| streaming | 421 |
| tenant | 361 |
| observability | 350 |
| config | 305 |
| worker | 220 |
| storage | 208 |
| ingestion | 199 |
| db | 111 |

Table 1. Size of the source packages.

Test run. Sixty-three unit tests are collected from 28 test files, and one more is skipped by marker, so the run reports 64. At the first run on a machine with Python 3.13 and no database, 61 passed, 1 was skipped and 2 failed. One failure was a password-hashing test that failed because the installed bcrypt 5.0 is incompatible with passlib 1.7.4; pinning bcrypt 4.0.1 fixed it. The other needs a trained readmission model in the database. With a local PostgreSQL 16 server, the schema from the repository's init script and the pin, 62 passed, 1 was skipped and 1 failed, with the message that no active readmission model was found. The nine integration tests need PostgreSQL and an S3-compatible object store; with PostgreSQL only, one passed, one failed and seven errored in setup because the object store was not reachable. Their full result is therefore not known.

Claims and evidence. Table 2 maps the 14 claims to their modules and tests. Five are covered by direct unit tests, seven are covered in part and two have no test. The partial ones include the models (only metric and threshold helpers are tested; nothing trains or runs the readmission, length-of-stay, mortality or sepsis models), the Kafka path (only the alert-rule functions are tested), the lake (path construction and a mocked Parquet writer, not the object store), and privacy (encryption and anonymization are tested, retention is not, and the compliance tests check that the summary lists the HIPAA, GDPR and Iranian requirements, not that the system meets them). The two without a test are the note-based ICD extraction and the Delta and Iceberg formats.

| Claim | Implementing modules | Unit tests | Status |
|---|---|---|---|
| CSV, HL7 v2, FHIR R4, DICOM ingestion | ingestion/*, interop/*, imaging/* | test_ingestion, test_fhir_parser, test_fhir_normalizer, test_fhir_interop, test_imaging_metadata | covered |
| Incremental ETL, schema validation, audit | etl/*, db/migrate | test_etl, test_etl_fixes, test_incremental, test_migrations | covered |
| Bronze, Silver, Gold lake on object storage | lake/* | test_data_lake (paths, mocked writer) | partial |
| Delta and Iceberg table formats | lake/spark_session, lake/catalog | none | not tested |
| Kafka stream processing and alerts | streaming/* | test_stream_processors (alert rules only) | partial |
| WebSocket delivery, e-mail and SMS | api, services/* | test_reports_notifications (reports, notifications) | partial |
| Interoperability profiles (SEPAS, US Core, IPS, Epic, HAPI) | interop/* | test_fhir_profiles, test_fhir_interop | covered |
| Readmission, length of stay, mortality and sepsis models | ml/readmission, ml/los, ml/mortality_sepsis, ml/vitals_monitor | test_regressor_metrics, test_metrics, test_thresholds (metric and threshold helpers only; no test trains or runs these models) | partial |
| Note-based ICD extraction | ml/nlp_notes | none | not tested |
| Calibration, drift monitoring, SHAP | ml/metrics, observability/drift, ml/explainability | test_metrics, test_observability (population stability index), test_explainability (one of three tests needs a trained model) | partial |
| JWT, RBAC, multi-factor authentication | security/* | test_auth_db, test_mfa | covered |
| Encryption, anonymization, consent and retention | security/phi_crypto, privacy/anonymizer, privacy/retention, privacy/compliance | test_phi_crypto, test_anonymizer, test_compliance (retention has no test) | partial |
| Multi-tenancy with quotas | tenant/* | test_tenant | covered |
| Containers and monitoring (Prometheus, Grafana, Loki) | docker/*, observability/* | test_observability (metrics only) | partial |

Table 2. Claims of the abstract, implementing code and unit-test evidence (audit by name search and reading the tests; 'partial' means that only a part of the claim is tested).

What was not measured. The repository contains no measurement of ETL throughput or latency, no load test, no temporal hold-out evaluation of any model, no drift detected on real data, no privacy audit and no run of the complete container stack. The sentence in the abstract that the platform was demonstrated on synthetic data is supported only at the level of unit tests with small synthetic records.


## 5. Discussion and limitations
The audit shows a codebase in which most claimed functions exist and are unit-tested, with gaps at the edges between components, in the model code, the streaming and lake paths and the integration tests, which are the parts that would show whether the system works as a whole. The test results depend on the environment, as the password-hashing failure shows: a dependency released after the code was written broke a test without any change to the code.

Limits of the audit. It is a static and unit-level audit. A name search can miss a test that exercises a function under another name, and a test that exists is not a proof that the function is correct. We did not run the container stack or the integration tests with an object store, and we did not review the code for security. The tests of compliance check that requirements are listed, which is not a compliance assessment. All data are synthetic, and no statement about clinical performance can be made.

Next steps. Run the integration tests in an environment with PostgreSQL and an object store; add tests that train and run the models, and tests for the note classifier, retention, the Kafka-to-dashboard path and the Delta and Iceberg formats; measure ETL throughput and latency on generated data at a stated size; evaluate the models on de-identified data from a partner hospital with a temporal hold-out; and obtain an ethics approval and a data-use agreement before any clinical data are used.


## 6. Conclusion
The platform integrates ingestion, a data lake, streaming, machine-learning operations, privacy controls and multi-tenancy in a single code base. Of 14 claimed functions, 5 have direct unit tests, 7 have partial tests and 2 have none, and the integrated system was not exercised end to end. The components are at technology readiness level 4; no performance or clinical statement is supported by the present evidence.


## Implementation and reproducibility
The study is the repository barekat-Big-Data-Analytics-in-Health (branch docs/srs-brs-trl4 with docs/SRS.md, docs/BRS.md and docs/TRL.md). Tests were run with pytest tests --ignore=tests/integration on 2026-11-04 (Linux, Python 3.13) and again with a local PostgreSQL 16.15 server; integration tests were run with pytest tests/integration -m integration with PostgreSQL only.


## Data and code availability
All test data are synthetic and generated in the tests. The code is the author's private repository and is available on request.


## Declarations
Author contributions: the author designed the study, wrote the code, ran the experiments, analysed the results and wrote the manuscript.

The author received no specific external funding for this work.

Competing interests: The author is the founder and chief executive of Petro Pala Toos, which develops industrial AI products and has filed patent applications in related application areas. No claim of those applications is disclosed, implemented or evaluated in this paper; all methods used here are standard published components.


## References
- Armbrust, M. et al. (2020) Delta Lake: high-performance ACID table storage over cloud object stores. Proceedings of the VLDB Endowment, 13(12), 3411–3424.
- Bender, D. and Sartipi, K. (2013) HL7 FHIR: an agile and RESTful approach to healthcare information exchange. Proceedings of the 26th IEEE International Symposium on Computer-Based Medical Systems, 326–331.
- Lundberg, S.M. and Lee, S.-I. (2017) A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems 30.
- Pianykh, O.S. (2012) Digital Imaging and Communications in Medicine (DICOM): A Practical Introduction and Survival Guide. 2nd edn. Springer.
- Sculley, D. et al. (2015) Hidden technical debt in machine learning systems. Advances in Neural Information Processing Systems 28.
