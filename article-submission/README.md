# Article submission content

Branch `article-submission-content` holds the material for the article planned for this product. The product code on the default branch is unchanged.

| Item | Value |
|------|-------|
| Target venue | MIE 2027 – Medical Informatics Europe |
| Type | conf |
| Deadline | rolling – فراخوان هنوز باز نشده است |
| Official page | https://mie2027.efmi.org/call-for-papers |
| Abstract rule (EasyChair conference) | Plain-text abstract pasted into the EasyChair form; avoid formatting, special symbols and references. Typical length 150–250 words; keywords 3–6. |

## Title
A Scalable Incremental ETL and Machine-Learning Platform for Health Big Data Using HL7/FHIR and DICOM

## Abstract (draft)
Hospitals and health networks hold clinical, imaging and laboratory data in separate systems and formats, which limits the use of machine learning for clinical decision support. This paper presents a big-data analytics platform for health that ingests data in HL7/FHIR, DICOM and CSV formats and loads it through an incremental extract-transform-load pipeline. The platform uses Kafka for streaming ingestion, Spark for distributed processing, object storage for imaging files and scheduled workers for recurring jobs, and exposes clinical machine-learning models and cohort analytics through an interactive dashboard. Patient identifiers are pseudonymised on ingestion and access is role-based. We evaluated the platform on [dataset, N records] by measuring ingestion throughput, incremental-load time and model performance for [clinical prediction task]. The pipeline processed [X] records per second and reduced the daily refresh time from [Y] to [Z] compared with full reloads. The prediction model reached an AUC of [W] on a held-out set. The results show that a standards-based incremental architecture can make heterogeneous health data available for analytics at reasonable cost, and they point to data harmonisation as the main effort in deployment.

**Keywords:** health big data; HL7 FHIR; DICOM; ETL; clinical machine learning

## Before submitting
1. Replace every `[bracketed]` placeholder with values measured by the team on real data; no number in the draft is a result.
2. Add author names and affiliations; confirm the abstract limits in the venue's author guidelines (the limits above are typical for the venue family).
3. Add the experiment scripts and data description used for the results to this branch.
4. The Word file for the submission system is prepared in the platform repository (`outputs/abstracts/`).
