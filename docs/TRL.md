# TRL assessment (evidence-based) – BAREKAT Big Data Analytics in Health

**Level reached: TRL 4 for the software components, on SYNTHETIC data only.** TRL 5 is not claimed.

## Evidence (2026-11-04, Python 3.13)
`pytest tests --ignore=tests/integration`: **61 passed, 1 skipped, 2 failed** (64 tests).

- The 2 failures are environmental, not defects of the logic: (1) `test_explain_admission_after_training` needs a PostgreSQL server on localhost:5432, which the check environment did not have; (2) `test_verify_password_bcrypt` failed because `passlib 1.7.4` is incompatible with `bcrypt` 5.0 (`ValueError` when hashing). Pinning `bcrypt==4.0.1` in `requirements.txt` fixes (2): the test passes with that version. (1) is expected to pass where PostgreSQL runs (CI).
- The integration tests (`tests/integration`) were not run (they need the full stack).

## Not done
- No real hospital data: all test records are synthetic, so the tests show that the code does what it is designed to do, not how it performs on a hospital.
- No load test, no measured ETL latency, no clinical validation of the readmission or other models, no privacy audit.
- Genomic data and wearables are not implemented.

## Next steps toward TRL 5
De-identified data from a partner hospital under an ethics approval and a data-use agreement, the integration tests in CI with PostgreSQL, a measured ETL throughput and a temporal hold-out validation of the models.
