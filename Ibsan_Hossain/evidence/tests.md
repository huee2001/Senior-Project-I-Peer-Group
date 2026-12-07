# Migration test evidence

Original recorded test results for Assignment 5. Both use the same source snapshot.

## T1 — Normal migration

- Requirement: F3, F4, C1
- Code snapshot SHA-256: `011326c9cb95dcd15744e60f300cf89d6aa8483635d0e4366864d7261387f0fb`
- Command: `python src/migration_app.py demo --rows 1000 --workers 2 --db evidence/normal.db`
- Setup: fresh SQLite destination; 1,000 generated valid employee rows; ten 100-row batches; fixed mapping; two worker processes.
- Expected: 1,000 loaded, 0 rejected, 0 missing, 0 duplicate, 0 mismatch.
- Observed: 1,000 loaded, 0 rejected, 0 missing, 0 duplicate, 0 mismatch.
- Limit: SQLite persistence is serialized by the coordinator; this does not establish PostgreSQL or multi-machine behavior.

### Raw console output

```text
B0001: completed loaded=100 rejected=0
B0002: completed loaded=100 rejected=0
B0003: completed loaded=100 rejected=0
B0004: completed loaded=100 rejected=0
B0005: completed loaded=100 rejected=0
B0006: completed loaded=100 rejected=0
B0007: completed loaded=100 rejected=0
B0008: completed loaded=100 rejected=0
B0009: completed loaded=100 rejected=0
B0010: completed loaded=100 rejected=0
workers: 2
elapsed_seconds: 0.999449
throughput_records_per_second: 1000.55
total: 1000
loaded: 1000
rejected: 0
missing: 0
duplicate: 0
mismatch: 0
```

## T3 — Failure and retry

- Requirement: C2
- Code snapshot SHA-256: `011326c9cb95dcd15744e60f300cf89d6aa8483635d0e4366864d7261387f0fb`
- Command: `python src/migration_app.py demo --rows 1000 --workers 2 --db evidence/adverse.db --fail-batch B0004 --fail-after 37`
- Setup: fresh SQLite destination; 1,000 generated valid employee rows; controlled failure in B0004 after 37 destination inserts and before commit.
- Expected: 0 B0004 rows after rollback; retry succeeds; final run has 1,000 loaded, 0 missing, 0 duplicate, 0 mismatch.
- Observed: 0 B0004 rows after rollback; retry succeeded; final run had 1,000 loaded, 0 missing, 0 duplicate, 0 mismatch.
- Recovery: the same B0004 identity is retried without resetting the database.
- Limit: the failure is injected inside the SQLite persistence path; it does not establish behavior for process death or PostgreSQL outage.

### Raw console output

```text
B0001: completed loaded=100 rejected=0
B0002: completed loaded=100 rejected=0
B0003: completed loaded=100 rejected=0
B0004: completed loaded=100 rejected=0
B0005: completed loaded=100 rejected=0
B0006: completed loaded=100 rejected=0
B0007: completed loaded=100 rejected=0
B0008: completed loaded=100 rejected=0
B0009: completed loaded=100 rejected=0
B0010: completed loaded=100 rejected=0
workers: 2
elapsed_seconds: 0.966639
throughput_records_per_second: 1034.51
failure_batch: B0004
failure: simulated failure after writing row 37 before commit
rows_after_rollback: 0
total: 1000
loaded: 1000
rejected: 0
missing: 0
duplicate: 0
mismatch: 0
```
