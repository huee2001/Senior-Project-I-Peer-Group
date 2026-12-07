from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sqlite3
import statistics
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from contextlib import contextmanager
from multiprocessing import get_context
from pathlib import Path
from typing import Iterable

BATCH_SIZE = 100
MAPPING_ID = "employee-fixed-v1"


@dataclass(frozen=True)
class BatchTransform:
    batch_id: str
    payload_hash: str
    accepted: list[dict]
    rejected: list[dict]


def generate_rows(count: int) -> list[dict]:
    rows = []
    for i in range(1, count + 1):
        rows.append(
            {
                "employee_number": f"E{i:06d}",
                "full_name": f"First{i} Last{i}",
                "hire_date": f"2021-{((i - 1) % 12) + 1:02d}-{((i - 1) % 28) + 1:02d}",
            }
        )
    return rows


def write_csv(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["employee_number", "full_name", "hire_date"]
        )
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    required = {"employee_number", "full_name", "hire_date"}
    if not rows:
        raise ValueError("input CSV is empty")
    if set(rows[0]) != required:
        missing = sorted(required - set(rows[0]))
        raise ValueError(f"missing required columns: {missing}")
    ids = [r["employee_number"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate employee_number in source")
    return rows


def split_batches(rows: list[dict]) -> list[tuple[str, list[dict]]]:
    batches = []
    for start in range(0, len(rows), BATCH_SIZE):
        index = start // BATCH_SIZE + 1
        batches.append((f"B{index:04d}", rows[start : start + BATCH_SIZE]))
    return batches


def _payload_hash(rows: list[dict]) -> str:
    raw = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def transform_row(row: dict) -> tuple[str, dict]:
    parts = row["full_name"].split()
    if len(parts) != 2:
        return (
            "rejected",
            {
                "source_id": row["employee_number"],
                "reason": "name_split_rule",
            },
        )
    return (
        "accepted",
        {
            "employee_id": row["employee_number"],
            "first_name": parts[0],
            "last_name": parts[1],
            "start_date": row["hire_date"],
        },
    )


def transform_batch(item: tuple[str, list[dict]]) -> BatchTransform:
    batch_id, rows = item
    accepted: list[dict] = []
    rejected: list[dict] = []
    for row in rows:
        kind, result = transform_row(row)
        if kind == "accepted":
            accepted.append(result)
        else:
            rejected.append(result)
    return BatchTransform(
        batch_id=batch_id,
        payload_hash=_payload_hash(rows),
        accepted=accepted,
        rejected=rejected,
    )


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=10)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session(db_path: Path):
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with db_session(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS migration_runs (
                run_id TEXT PRIMARY KEY,
                mapping_id TEXT NOT NULL,
                worker_count INTEGER NOT NULL,
                status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS batches (
                run_id TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                payload_hash TEXT NOT NULL,
                row_count INTEGER NOT NULL,
                loaded_count INTEGER NOT NULL DEFAULT 0,
                rejected_count INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL,
                PRIMARY KEY (run_id, batch_id),
                FOREIGN KEY (run_id) REFERENCES migration_runs(run_id)
            );

            CREATE TABLE IF NOT EXISTS employees (
                run_id TEXT NOT NULL,
                employee_id TEXT NOT NULL,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                PRIMARY KEY (run_id, employee_id)
            );

            CREATE TABLE IF NOT EXISTS rejected_records (
                run_id TEXT NOT NULL,
                source_id TEXT NOT NULL,
                batch_id TEXT NOT NULL,
                reason TEXT NOT NULL,
                PRIMARY KEY (run_id, source_id)
            );
            """
        )


def create_run(db_path: Path, run_id: str, workers: int) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "INSERT INTO migration_runs(run_id, mapping_id, worker_count, status) VALUES (?, ?, ?, ?)",
            (run_id, MAPPING_ID, workers, "running"),
        )


def process_transformed_batch(
    db_path: Path,
    run_id: str,
    transformed: BatchTransform,
    source_row_count: int,
    fail_after: int | None = None,
) -> dict:
    """Persist one transformed batch atomically.

    If fail_after is set, raise after that many accepted rows have been inserted
    but before commit. SQLite rollback should leave zero final rows from the batch.
    """
    conn = connect(db_path)
    try:
        existing = conn.execute(
            "SELECT payload_hash, status, loaded_count, rejected_count FROM batches WHERE run_id=? AND batch_id=?",
            (run_id, transformed.batch_id),
        ).fetchone()
        if existing:
            old_hash, status, loaded_count, rejected_count = existing
            if old_hash != transformed.payload_hash:
                return {"status": "batch_identity_conflict", "batch_id": transformed.batch_id}
            if status == "completed":
                return {
                    "status": "completed",
                    "batch_id": transformed.batch_id,
                    "loaded_count": loaded_count,
                    "rejected_count": rejected_count,
                    "reused_saved_result": True,
                }

        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """
            INSERT INTO batches(run_id,batch_id,payload_hash,row_count,status)
            VALUES(?,?,?,?,?)
            ON CONFLICT(run_id,batch_id) DO UPDATE SET
                payload_hash=excluded.payload_hash,
                row_count=excluded.row_count,
                status='processing',
                loaded_count=0,
                rejected_count=0
            """,
            (run_id, transformed.batch_id, transformed.payload_hash, source_row_count, "processing"),
        )

        written = 0
        for row in transformed.accepted:
            conn.execute(
                "INSERT INTO employees(run_id,employee_id,first_name,last_name,start_date,batch_id) VALUES(?,?,?,?,?,?)",
                (
                    run_id,
                    row["employee_id"],
                    row["first_name"],
                    row["last_name"],
                    row["start_date"],
                    transformed.batch_id,
                ),
            )
            written += 1
            if fail_after is not None and written == fail_after:
                raise RuntimeError(f"simulated failure after writing row {fail_after} before commit")

        for row in transformed.rejected:
            conn.execute(
                "INSERT INTO rejected_records(run_id,source_id,batch_id,reason) VALUES(?,?,?,?)",
                (run_id, row["source_id"], transformed.batch_id, row["reason"]),
            )

        conn.execute(
            "UPDATE batches SET loaded_count=?, rejected_count=?, status='completed' WHERE run_id=? AND batch_id=?",
            (len(transformed.accepted), len(transformed.rejected), run_id, transformed.batch_id),
        )
        conn.commit()
        return {
            "status": "completed",
            "batch_id": transformed.batch_id,
            "loaded_count": len(transformed.accepted),
            "rejected_count": len(transformed.rejected),
            "reused_saved_result": False,
        }
    except Exception:
        conn.rollback()
        # Record failure separately, so the failed state is visible while the
        # destination writes from the failed transaction remain rolled back.
        with db_session(db_path) as recovery:
            recovery.execute(
                """
                INSERT INTO batches(run_id,batch_id,payload_hash,row_count,status)
                VALUES(?,?,?,?,?)
                ON CONFLICT(run_id,batch_id) DO UPDATE SET status='failed'
                """,
                (run_id, transformed.batch_id, transformed.payload_hash, source_row_count, "failed"),
            )
        raise
    finally:
        conn.close()


def reconcile(db_path: Path, run_id: str, source_rows: list[dict]) -> dict:
    expected = {r["employee_number"] for r in source_rows}
    expected_values = {}
    rejected_expected = set()
    for row in source_rows:
        kind, result = transform_row(row)
        if kind == "accepted":
            expected_values[result["employee_id"]] = (
                result["first_name"],
                result["last_name"],
                result["start_date"],
            )
        else:
            rejected_expected.add(result["source_id"])

    with db_session(db_path) as conn:
        employee_rows = conn.execute(
            "SELECT employee_id,first_name,last_name,start_date FROM employees WHERE run_id=?",
            (run_id,),
        ).fetchall()
        rejected_rows = conn.execute(
            "SELECT source_id FROM rejected_records WHERE run_id=?",
            (run_id,),
        ).fetchall()

    loaded_ids = [r[0] for r in employee_rows]
    rejected_ids = [r[0] for r in rejected_rows]
    accounted = set(loaded_ids) | set(rejected_ids)
    missing = sorted(expected - accounted)
    duplicates = len(loaded_ids) - len(set(loaded_ids))
    mismatches = 0
    for employee_id, first_name, last_name, start_date in employee_rows:
        if expected_values.get(employee_id) != (first_name, last_name, start_date):
            mismatches += 1

    return {
        "total": len(source_rows),
        "loaded": len(loaded_ids),
        "rejected": len(rejected_ids),
        "missing": len(missing),
        "duplicate": duplicates,
        "mismatch": mismatches,
    }


def run_migration(
    source_rows: list[dict],
    workers: int,
    db_path: Path,
    run_id: str = "R001",
    fail_batch: str | None = None,
    fail_after: int | None = None,
    retry_failed: bool = True,
    quiet: bool = False,
) -> dict:
    if db_path.exists():
        db_path.unlink()
    init_db(db_path)
    create_run(db_path, run_id, workers)
    batches = split_batches(source_rows)

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn")) as pool:
        transformed_batches = list(pool.map(transform_batch, batches))

    failure_observation = None
    for (batch_id, source_batch), transformed in zip(batches, transformed_batches):
        inject = fail_after if batch_id == fail_batch else None
        try:
            result = process_transformed_batch(
                db_path, run_id, transformed, len(source_batch), fail_after=inject
            )
        except RuntimeError as exc:
            with db_session(db_path) as conn:
                remaining = conn.execute(
                    "SELECT COUNT(*) FROM employees WHERE run_id=? AND batch_id=?",
                    (run_id, batch_id),
                ).fetchone()[0]
            failure_observation = {
                "batch_id": batch_id,
                "error": str(exc),
                "rows_after_rollback": remaining,
            }
            if not retry_failed:
                raise
            result = process_transformed_batch(
                db_path, run_id, transformed, len(source_batch), fail_after=None
            )
        if not quiet:
            print(
                f"{result['batch_id']}: {result['status']} "
                f"loaded={result.get('loaded_count',0)} rejected={result.get('rejected_count',0)}"
            )

    summary = reconcile(db_path, run_id, source_rows)
    elapsed = time.perf_counter() - start
    with db_session(db_path) as conn:
        conn.execute("UPDATE migration_runs SET status='completed' WHERE run_id=?", (run_id,))

    return {
        "workers": workers,
        "elapsed_seconds": elapsed,
        "throughput_records_per_second": len(source_rows) / elapsed if elapsed else 0.0,
        "summary": summary,
        "failure_observation": failure_observation,
    }


def print_result(result: dict) -> None:
    summary = result["summary"]
    print(f"workers: {result['workers']}")
    print(f"elapsed_seconds: {result['elapsed_seconds']:.6f}")
    print(f"throughput_records_per_second: {result['throughput_records_per_second']:.2f}")
    if result["failure_observation"]:
        f = result["failure_observation"]
        print(f"failure_batch: {f['batch_id']}")
        print(f"failure: {f['error']}")
        print(f"rows_after_rollback: {f['rows_after_rollback']}")
    print(f"total: {summary['total']}")
    print(f"loaded: {summary['loaded']}")
    print(f"rejected: {summary['rejected']}")
    print(f"missing: {summary['missing']}")
    print(f"duplicate: {summary['duplicate']}")
    print(f"mismatch: {summary['mismatch']}")


def benchmark(rows_count: int, runs: int, output_csv: Path) -> list[dict]:
    source = generate_rows(rows_count)
    results = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for workers in (1, 2):
            for run_number in range(1, runs + 1):
                db_path = tmp / f"bench_w{workers}_{run_number}.db"
                result = run_migration(
                    source,
                    workers=workers,
                    db_path=db_path,
                    run_id=f"BENCH-W{workers}-{run_number}",
                    quiet=True,
                )
                row = {
                    "workers": workers,
                    "run": run_number,
                    "rows": rows_count,
                    "elapsed_seconds": round(result["elapsed_seconds"], 6),
                    "throughput_records_per_second": round(
                        result["throughput_records_per_second"], 2
                    ),
                    **result["summary"],
                }
                results.append(row)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    return results


def benchmark_summary(results: list[dict]) -> dict:
    by_workers = {1: [], 2: []}
    for row in results:
        by_workers[int(row["workers"])].append(float(row["throughput_records_per_second"]))
    med1 = statistics.median(by_workers[1])
    med2 = statistics.median(by_workers[2])
    pct = ((med2 - med1) / med1 * 100.0) if med1 else 0.0
    return {
        "one_worker_median_rps": med1,
        "two_worker_median_rps": med2,
        "percent_change": pct,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Small distributed data-migration prototype")
    sub = parser.add_subparsers(dest="cmd", required=True)

    demo = sub.add_parser("demo", help="run the end-to-end migration")
    demo.add_argument("--rows", type=int, default=1000)
    demo.add_argument("--workers", type=int, choices=(1, 2), default=2)
    demo.add_argument("--db", type=Path, default=Path("run.db"))
    demo.add_argument("--fail-batch", default=None)
    demo.add_argument("--fail-after", type=int, default=None)

    bench = sub.add_parser("benchmark", help="compare one worker with two workers")
    bench.add_argument("--rows", type=int, default=100000)
    bench.add_argument("--runs", type=int, default=5)
    bench.add_argument("--output", type=Path, default=Path("evidence/benchmark.csv"))

    args = parser.parse_args()
    if args.cmd == "demo":
        source = generate_rows(args.rows)
        result = run_migration(
            source,
            workers=args.workers,
            db_path=args.db,
            fail_batch=args.fail_batch,
            fail_after=args.fail_after,
        )
        print_result(result)
    else:
        results = benchmark(args.rows, args.runs, args.output)
        summary = benchmark_summary(results)
        print(f"one_worker_median_rps: {summary['one_worker_median_rps']:.2f}")
        print(f"two_worker_median_rps: {summary['two_worker_median_rps']:.2f}")
        print(f"percent_change: {summary['percent_change']:.2f}%")
        print(f"raw_csv: {args.output}")


if __name__ == "__main__":
    main()
