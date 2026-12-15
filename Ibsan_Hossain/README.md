# Distributed Data Migration Prototype

This README belongs to the single current design document, [`DESIGN.md`](DESIGN.md). Earlier competing design drafts referenced in Assignment 3 feedback have been retired from the current `Ibsan_Hossain` folder; the candidate background and problem-understanding paper are supporting documents, not alternate design versions.

This is the final Semester I reproducible prototype for the B2 distributed data-migration project. It implements one small end-to-end path: synthetic employee rows are divided into 100-row batches, worker processes apply the fixed employee mapping, the coordinator stores each batch atomically in SQLite, and reconciliation reports loaded, rejected, missing, duplicate, and mismatched records.

## Prerequisites

- Python 3.13 (standard library only)
- No third-party packages are required.

The current prototype uses SQLite because it is available with Python and makes the Semester I evidence reproducible in CI. PostgreSQL remains the planned Semester II destination and is not claimed as implemented evidence here.

## Normal run

From the `Ibsan_Hossain` project directory:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db normal.db
```

Expected final summary:

```text
total: 1000
loaded: 1000
rejected: 0
missing: 0
duplicate: 0
mismatch: 0
```

The command also prints one status line per 100-row batch.

## Selected adverse run

This reproduces the Assignment 4 B0004 failure boundary. The fourth 100-row batch fails after 37 destination inserts but before commit. The transaction is rolled back, the script verifies that zero B0004 rows remained, and then the same batch is retried.

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db adverse.db --fail-batch B0004 --fail-after 37
```

Expected evidence includes:

```text
failure_batch: B0004
failure: simulated failure after writing row 37 before commit
rows_after_rollback: 0
loaded: 1000
missing: 0
duplicate: 0
mismatch: 0
```

This recovery preserves the same database. Do not delete the database between the failed first attempt and the retry; the code performs rollback and retry inside the same run.

## Committed batch when the completion reply is lost

Assignment 3 feedback asked for the case where the database commit succeeds but the completion reply disappears. The current persistence logic distinguishes that case from a pre-commit rollback by reading the saved batch record before inserting:

1. Retry with the same `run_id`, `batch_id`, and identical payload.
2. If the saved payload hash matches and the saved batch status is `completed`, return the stored `loaded_count` and `rejected_count`.
3. The response marks `reused_saved_result: true`; no destination rows are inserted again.
4. If the same batch ID is paired with a different payload hash, return `batch_identity_conflict`.

This recovery rule is implemented in `process_transformed_batch` inside [`src/migration_app.py`](src/migration_app.py). The final recorded Semester I evidence does **not** claim a separate injected lost-reply experiment; that dedicated verification remains part of the Semester II concurrency/recovery work.

## Automated tests

```bash
python -m unittest discover -s tests -v
```

Expected result: two tests pass: the normal end-to-end path and the controlled row-37 rollback/retry path.

## Benchmark

```bash
python src/migration_app.py benchmark --rows 100000 --runs 5 --output evidence/benchmark.csv
```

This runs the same 100,000 synthetic records five times with one worker and five times with two workers. Each trial uses a fresh SQLite database. The command records elapsed seconds, records per second, and reconciliation counts, then prints the median throughput for each worker count.

## Clean reset vs recovery

- **Clean reset for a new experiment:** remove an old `normal.db`, `adverse.db`, or benchmark database before starting a new independent run. The program also replaces the specified demo database at the start of a new command.
- **Recovery inside the adverse test:** do **not** reset the database after the simulated row-37 failure. The failed transaction rolls back and the same B0004 identity is retried in the same run.

## Diagnosis

If a run does not match the expected result:

1. Run `python -m unittest discover -s tests -v`. Both tests should pass.
2. Check the final `missing`, `duplicate`, and `mismatch` counts. Any nonzero value is a correctness failure.
3. For the adverse run, confirm `rows_after_rollback: 0`. A nonzero value means the batch transaction no longer satisfies the selected rollback rule.
4. Preserve the database and console output before changing code. The current prototype does not automatically resume after an unexpected process crash or database outage.
5. Treat throughput separately from correctness. Performance comparisons are meaningful only when the workload, batch size, worker count, reset procedure, and machine environment are kept the same.

## Recorded evidence

The executable experiment/prototype script is [`src/migration_app.py`](src/migration_app.py). This is the script readers should use to repeat the normal, adverse, and benchmark checks.

- Normal and adverse evidence: [`evidence/tests.md`](evidence/tests.md)
- Raw benchmark trials: [`evidence/benchmark.csv`](evidence/benchmark.csv)
- Benchmark method, environment, and interpretation: [`evidence/benchmark.md`](evidence/benchmark.md)
- Hosted CI result and output: [`evidence/ci.md`](evidence/ci.md)
- Tested implementation SHA-256: `011326c9cb95dcd15744e60f300cf89d6aa8483635d0e4366864d7261387f0fb`

The implementation code used by these recorded results was not changed for Assignment 6; the final assignment reconciles documentation and the Semester II continuation plan.

## Final Semester I boundary

Implemented: CLI input generation, 100-row batching, one/two worker-process transformation, fixed mapping, transactional SQLite persistence, controlled failure injection, retry, reconciliation, tests, and benchmark command.

Reused: Python `concurrent.futures`, `sqlite3`, CSV/JSON/hash libraries, and GitHub Actions runner environment.

Simulated: the worker/database failure after row 37.

Deferred to Semester II: PostgreSQL integration, web upload and interactive mapping, safe concurrent destination loading, browser monitoring UI, file-based change tracking, production authentication, and multi-machine deployment. Automatic resume after an unexpected process crash is also not implemented.

Persistent-state boundary: SQLite is the current source of truth for committed run metadata, batch status/counts, destination employee rows, and rejected-row records. The mapping ID is stored with the run, but the complete mapping definition and source payload are not durable enough for safe automatic crash resume. See Section 4 of `DESIGN.md` for the full ownership table.
