# Distributed Data Migration Prototype

This is the Assignment 5 walking skeleton for the B2 distributed data-migration project. It implements one small end-to-end path: synthetic employee rows are divided into 100-row batches, worker processes apply the fixed employee mapping, the coordinator stores each batch atomically in SQLite, and reconciliation reports loaded, rejected, missing, duplicate, and mismatched records.

## Prerequisites

- Python 3.13 (standard library only)
- No third-party packages are required.

The current walking skeleton uses SQLite because it is available with Python and makes the prototype reproducible in CI. PostgreSQL remains the planned Semester II destination and is not claimed as implemented evidence here.

## Normal run

From the `Ibsan_Hossain` project directory (run `cd Ibsan_Hossain` first if you are at the shared repository root):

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

This reproduces the Assignment 4 B04 failure boundary. The fourth 100-row batch fails after 37 destination inserts but before commit. The transaction is rolled back, the script verifies that zero B04 rows remained, and then the same batch is retried.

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
- **Recovery inside the adverse test:** do **not** reset the database after the simulated row-37 failure. The failed transaction rolls back and the same B04 identity is retried in the same run.

## Current boundary

Implemented: CLI input generation, 100-row batching, one/two worker-process transformation, fixed mapping, transactional SQLite persistence, controlled failure injection, retry, reconciliation, tests, and benchmark command.

Reused: Python `concurrent.futures`, `sqlite3`, CSV/JSON/hash libraries, and GitHub Actions runner environment.

Simulated: the worker/database failure after row 37.

Incomplete/deferred: PostgreSQL integration, web upload and interactive mapping, browser monitoring UI, file-based change tracking, production authentication, and multi-machine deployment.
