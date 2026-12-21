"""Finals demo based on the submitted Assignment 6 DESIGN.md.

Run with Python 3.13 (standard library only). The original Semester I
migration engine is reused. This driver adds CSV input, visible recovery
steps, an explicit simulated lost reply, and database-backed verification.
Every demonstration creates a new database; earlier runs are never reset.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import freeze_support, get_context
from pathlib import Path

from migration_app import (
    BATCH_SIZE, MAPPING_ID, create_run, db_session, init_db,
    process_transformed_batch, split_batches, transform_batch,
)

DEFAULT_INPUT = Path(__file__).resolve().parent / "sample_employees.csv"
TARGET = "B0004"
FIELDS = ("employee_number", "full_name", "hire_date")


def load_input(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(FIELDS) or set(headers) != set(FIELDS):
            raise ValueError("CSV must contain employee_number, full_name, hire_date exactly once")
        rows = list(reader)
    if not rows:
        raise ValueError("CSV contains no employee records")
    seen = set()
    for line, row in enumerate(rows, 2):
        if None in row or any(row.get(k) is None for k in FIELDS):
            raise ValueError(f"Malformed CSV row at line {line}")
        if not row["employee_number"].strip() or not row["hire_date"].strip():
            raise ValueError(f"Missing employee ID or hire date at line {line}")
        if row["employee_number"] in seen:
            raise ValueError(f"Duplicate employee_number at line {line}")
        seen.add(row["employee_number"])
    return rows


_START_BARRIER = None


def init_worker(barrier):
    global _START_BARRIER
    _START_BARRIER = barrier


def worker_group(items):
    """Synchronize the demo groups, then transform each assigned batch."""
    _START_BARRIER.wait(timeout=30)
    return [(os.getpid(), transform_batch(item)) for item in items]


def saved_batch(db, run_id, batch_id):
    with db_session(db) as conn:
        row = conn.execute(
            "SELECT status, payload_hash, row_count, loaded_count, rejected_count "
            "FROM batches WHERE run_id=? AND batch_id=?", (run_id, batch_id)
        ).fetchone()
        employees = conn.execute(
            "SELECT employee_id,first_name,last_name,start_date FROM employees "
            "WHERE run_id=? AND batch_id=? ORDER BY employee_id", (run_id, batch_id)
        ).fetchall()
        rejected = conn.execute(
            "SELECT source_id,reason FROM rejected_records WHERE run_id=? AND batch_id=? "
            "ORDER BY source_id", (run_id, batch_id)
        ).fetchall()
    return row, employees, rejected


def verify_records(db, run_id, rows):
    """Check all source IDs, expected values, rejection reasons and batch totals."""
    expected_loaded = {}
    expected_rejected = {}
    for row in rows:
        names = row["full_name"].split()
        if len(names) == 2:
            expected_loaded[row["employee_number"]] = (names[0], names[1], row["hire_date"])
        else:
            expected_rejected[row["employee_number"]] = "name_split_rule"
    with db_session(db) as conn:
        loaded = conn.execute("SELECT employee_id,first_name,last_name,start_date FROM employees WHERE run_id=?", (run_id,)).fetchall()
        rejected = conn.execute("SELECT source_id,reason FROM rejected_records WHERE run_id=?", (run_id,)).fetchall()
        batches = conn.execute("SELECT batch_id,status,row_count,loaded_count,rejected_count FROM batches WHERE run_id=? ORDER BY batch_id", (run_id,)).fetchall()
    actual_loaded = {r[0]: tuple(r[1:]) for r in loaded}
    actual_rejected = dict(rejected)
    ids = [r[0] for r in loaded] + [r[0] for r in rejected]
    expected_ids = set(expected_loaded) | set(expected_rejected)
    summary = {
        "total": len(rows), "loaded": len(loaded), "rejected": len(rejected),
        "missing": len(expected_ids - set(ids)),
        "duplicate": len(ids) - len(set(ids)),
        "mismatch": sum(actual_loaded.get(k) != expected_loaded.get(k) for k in set(actual_loaded) | set(expected_loaded))
                    + sum(actual_rejected.get(k) != expected_rejected.get(k) for k in set(actual_rejected) | set(expected_rejected)),
        "unexpected": len(set(ids) - expected_ids),
    }
    expected_batches = split_batches(rows)
    batch_ok = len(batches) == len(expected_batches) and all(
        b[0] == bid and b[1] == "completed" and b[2] == len(source)
        and b[3] == sum(len(r["full_name"].split()) == 2 for r in source)
        and b[4] == len(source) - b[3]
        for b, (bid, source) in zip(batches, expected_batches)
    )
    summary["completed_batches"] = sum(b[1] == "completed" for b in batches)
    summary["verified"] = (batch_ok and len(ids) == len(rows)
        and not any(summary[k] for k in ("missing", "duplicate", "mismatch", "unexpected")))
    return summary, loaded


def run_demo(scenario, input_path=DEFAULT_INPUT, workers=2, output_dir=None, emit=print):
    if scenario not in ("normal", "rollback", "lost-reply") or workers not in (1, 2):
        raise ValueError("Invalid scenario or worker count")
    rows = load_input(Path(input_path))
    batches = split_batches(rows)
    if scenario != "normal" and len(batches) < 4:
        raise ValueError("Recovery scenarios require a fourth batch (B0004)")
    if scenario == "rollback" and sum(len(r["full_name"].split()) == 2 for r in batches[3][1]) < 37:
        raise ValueError("Rollback demo needs at least 37 accepted rows in B0004")
    parent = Path(output_dir) if output_dir else None
    if parent:
        parent.mkdir(parents=True, exist_ok=True)
    db = Path(tempfile.mkdtemp(prefix="migration-finals-", dir=parent)) / "migration.db"
    run_id = "R001"
    init_db(db)
    create_run(db, run_id, workers)
    emit("=" * 68)
    emit(f"DISTRIBUTED DATA MIGRATION | {scenario.upper()}")
    emit("=" * 68)
    emit(f"INPUT: {Path(input_path).name} | {len(rows):,} source records")
    emit("Source example: " + json.dumps(rows[0]))
    emit(f"Mapping: {MAPPING_ID}")
    emit("  employee_number -> employee_id")
    emit("  full_name       -> first_name + last_name")
    emit("  hire_date       -> start_date")
    emit(f"ACTION: {len(batches)} batches (max {BATCH_SIZE} rows); process pool size {workers}")
    emit("Workers transform; coordinator alone writes SQLite transactions.\n")
    # Assign disjoint round-robin groups. The barrier ensures each active
    # worker starts its own group before either can finish the tiny workload.
    # This is a demonstration-only scheduling choice, not a benchmark.
    active_workers = min(workers, len(batches))
    ctx = get_context("spawn")
    groups = [batches[i::active_workers] for i in range(active_workers)]
    barrier = ctx.Barrier(active_workers)
    with ProcessPoolExecutor(max_workers=active_workers, mp_context=ctx,
                             initializer=init_worker, initargs=(barrier,)) as pool:
        group_results = list(pool.map(worker_group, groups))
    by_id = {batch.batch_id: (pid, batch) for group in group_results for pid, batch in group}
    transformed = [by_id[bid] for bid, _ in batches]
    observed_pids = sorted({p for p, _ in transformed})
    if len(observed_pids) != active_workers:
        raise RuntimeError("Expected distinct worker processes were not observed")
    emit("Observed worker process IDs: " + ", ".join(map(str, observed_pids)))
    observation = None
    for (bid, source), (pid, batch) in zip(batches, transformed):
        if bid == TARGET and scenario == "rollback":
            emit(f"\n[RECOVERY] Inject pre-commit failure in {bid} after insert 37.")
            try:
                process_transformed_batch(db, run_id, batch, len(source), fail_after=37)
            except RuntimeError as exc:
                emit(f"  Controlled failure: {exc}")
            else:
                raise RuntimeError("Expected failure did not happen")
            record, accepted, rejected = saved_batch(db, run_id, bid)
            emit(f"  Saved batch state: {record[0] if record else 'missing'}")
            emit(f"  Destination rows after rollback: {len(accepted)}")
            emit(f"  Rejection rows after rollback: {len(rejected)}")
            if not record or record[0] != "failed" or accepted or rejected:
                raise RuntimeError("Rollback verification failed")
            emit(f"  Retry the same {bid}, same run and payload.")
            result = process_transformed_batch(db, run_id, batch, len(source))
            observation = {"rows_after_rollback": len(accepted), "rejected_after_rollback": len(rejected), "retry": result}
            emit("  Retry response: " + json.dumps(result))
        elif bid == TARGET and scenario == "lost-reply":
            emit(f"\n[RECOVERY] Commit {bid}, then simulate discarding its completion reply.")
            # Commit successfully; do not deliver the returned result to the simulated caller.
            process_transformed_batch(db, run_id, batch, len(source))
            before = saved_batch(db, run_id, bid)
            record, accepted, rejected = before
            if not record or record[0] != "completed":
                raise RuntimeError("Expected committed batch was not saved")
            emit(f"  Persisted state: {record[0]} | loaded={record[3]} rejected={record[4]}")
            emit(f"  Destination rows before replay: {len(accepted)}")
            emit(f"  Re-submit same run ID, batch ID and payload hash ({batch.payload_hash[:12]}...).")
            result = process_transformed_batch(db, run_id, batch, len(source))
            after = saved_batch(db, run_id, bid)
            emit("  Replayed response: " + json.dumps(result))
            emit(f"  Destination rows after replay: {len(after[1])}")
            emit(f"  Saved batch and row contents unchanged: {before == after}")
            if not result.get("reused_saved_result") or before != after:
                raise RuntimeError("Lost-reply recovery verification failed")
            observation = {"rows_before_replay": len(accepted), "rows_after_replay": len(after[1]), "unchanged": before == after, "replay": result}
        else:
            result = process_transformed_batch(db, run_id, batch, len(source))
        if result.get("status") != "completed":
            raise RuntimeError(f"Unexpected batch response: {result}")
        emit(f"  {bid} | worker PID {pid} | {result['status']} | loaded={result['loaded_count']} rejected={result['rejected_count']}")
    summary, loaded = verify_records(db, run_id, rows)
    with db_session(db) as conn:
        conn.execute("UPDATE migration_runs SET status=? WHERE run_id=?", ("completed" if summary["verified"] else "failed", run_id))
    emit("\nOUTCOME: RECONCILIATION (read from SQLite)")
    for k, v in summary.items():
        emit(f"  {k:20s}: {v}")
    if loaded:
        example = dict(zip(("employee_id", "first_name", "last_name", "start_date"), min(loaded)))
        emit("Destination example: " + json.dumps(example))
    emit(f"Saved database: {db}")
    emit("RESULT: " + ("PASS" if summary["verified"] else "FAIL"))
    if not summary["verified"]:
        raise RuntimeError("Final reconciliation failed")
    return {"summary": summary, "observation": observation, "database": db, "worker_pids": observed_pids}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=("normal", "rollback", "lost-reply"), default="normal")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Synthetic CSV file (default: supplied sample)")
    parser.add_argument("--workers", type=int, choices=(1, 2), default=2)
    parser.add_argument("--output-dir", type=Path, help="Optional parent for newly created database directories")
    args = parser.parse_args()
    try:
        run_demo(args.scenario, args.input, args.workers, args.output_dir)
    except (ValueError, OSError, csv.Error, RuntimeError) as exc:
        parser.exit(1, f"Demo failed: {exc}\n")


if __name__ == "__main__":
    freeze_support()
    main()
