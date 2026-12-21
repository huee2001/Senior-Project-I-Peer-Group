"""Matched worker benchmark on a separate legacy-date migration workload."""
from __future__ import annotations
import argparse, csv, locale, os, platform, sqlite3, statistics, tempfile, time
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta
from multiprocessing import freeze_support, get_context
from pathlib import Path
from migration_app import (BatchTransform, _payload_hash, create_run, db_session,
                           init_db, process_transformed_batch, split_batches)

# Keep month names consistent between parent and spawned workers on Windows.
locale.setlocale(locale.LC_TIME, 'C')
FORMATS = ('%Y-%m-%d', '%m/%d/%Y', '%d %b %Y')
GROUP_SIZE = 10  # Communication grouping only; transactions remain 100 rows.

def fixture(count):
    rows, expected = [], []
    for i in range(1, count + 1):
        day = date(1990, 1, 1) + timedelta(days=(i * 17) % 13000)
        eid, first, last = f'E{i:07d}', f'First{i}', f'Last{i}'
        rows.append(dict(employee_number=eid, full_name=f'{first} {last}',
                         hire_date=day.strftime(FORMATS[(i-1) % len(FORMATS)])))
        expected.append((eid, first, last, day.isoformat(), f'B{(i-1)//100+1:04d}'))
    return rows, expected

def normalize_date(value):
    fmt = FORMATS[1] if '/' in value else FORMATS[2] if ' ' in value else FORMATS[0]
    return datetime.strptime(value, fmt).date().isoformat()

def validated_batch(item):
    bid, rows = item
    accepted, rejected = [], []
    for row in rows:
        names = row['full_name'].split()
        if len(names) != 2:
            rejected.append(dict(source_id=row['employee_number'], reason='name_split_rule'))
            continue
        try:
            start_date = normalize_date(row['hire_date'])
        except ValueError:
            rejected.append(dict(source_id=row['employee_number'], reason='invalid_hire_date'))
            continue
        accepted.append(dict(employee_id=row['employee_number'], first_name=names[0],
                             last_name=names[1], start_date=start_date))
    return BatchTransform(bid, _payload_hash(rows), accepted, rejected)

def transform_group(group):
    return os.getpid(), [validated_batch(item) for item in group]

def trial(rows, expected, workers, db):
    init_db(db)
    create_run(db, 'BENCH', workers)
    batches = split_batches(rows)
    groups = [batches[i:i+GROUP_SIZE] for i in range(0, len(batches), GROUP_SIZE)]
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context('spawn')) as pool:
        transformed_groups = list(pool.map(transform_group, groups, chunksize=1))
    transform_elapsed = time.perf_counter() - start
    pids = set()
    persist_start = time.perf_counter()
    for pid, transformed in transformed_groups:
        pids.add(pid)
        for batch in transformed:
            result = process_transformed_batch(db, 'BENCH', batch, len(batch.accepted)+len(batch.rejected))
            if result['status'] != 'completed':
                raise RuntimeError(f'Batch did not complete: {result}')
    persist_elapsed = time.perf_counter() - persist_start
    with db_session(db) as conn:
        actual = conn.execute('SELECT employee_id,first_name,last_name,start_date,batch_id FROM employees WHERE run_id=? ORDER BY employee_id', ('BENCH',)).fetchall()
        rejected = conn.execute('SELECT source_id FROM rejected_records WHERE run_id=?', ('BENCH',)).fetchall()
        saved = conn.execute('SELECT batch_id,status,row_count,loaded_count,rejected_count FROM batches WHERE run_id=? ORDER BY batch_id', ('BENCH',)).fetchall()
        expected_batches = [(bid, 'completed', len(part), len(part), 0) for bid, part in batches]
        verified = actual == expected and not rejected and sorted(saved) == sorted(expected_batches)
        conn.execute('UPDATE migration_runs SET status=? WHERE run_id=?', ('completed' if verified else 'failed', 'BENCH'))
    total_elapsed = time.perf_counter() - start
    if not verified or len(pids) != workers:
        raise RuntimeError(f'Verification or worker participation failed: {verified}, {pids}')
    return dict(workers=workers, rows=len(rows), transform_seconds=transform_elapsed,
                load_seconds=persist_elapsed, total_seconds=total_elapsed,
                transform_rps=len(rows)/transform_elapsed, total_rps=len(rows)/total_elapsed,
                loaded=len(actual), rejected=len(rejected), verified=verified,
                observed_workers=len(pids))

def benchmark(count, runs, output):
    if not 2000 <= count <= 1000000 or runs < 1:
        raise ValueError('Use 2,000–1,000,000 rows and at least one trial per mode.')
    rows, expected = fixture(count)
    print('LEGACY DATE NORMALIZATION + MIGRATION BENCHMARK', flush=True)
    print(f'Python {platform.python_version()} | {platform.platform()} | CPUs visible: {os.cpu_count()} | SQLite {sqlite3.sqlite_version}', flush=True)
    print(f'{count:,} identical source rows per trial; {runs} trials per worker count; 100-row transactions.', flush=True)
    print('Dates: ISO, US slash, day + month name -> validated ISO dates.', flush=True)
    print('Same algorithms, IPC grouping, inputs, transaction rules and verification for both modes.', flush=True)
    print('Transformation includes process startup, IPC and shutdown. Total also includes loading and reconciliation; excludes fixture generation, batch preparation and empty DB setup.', flush=True)
    results = []
    output.parent.mkdir(parents=True, exist_ok=True)
    # Start fresh and save every completed trial, even if a later run is interrupted.
    output.write_text('', encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='finals-bench-') as temp:
        for run in range(1, runs + 1):
            for w in ((1, 2) if run % 2 else (2, 1)):
                row = trial(rows, expected, w, Path(temp)/f'{run}-{w}.db')
                row['trial'] = run
                results.append(row)
                with output.open('a', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=list(row))
                    if len(results) == 1:
                        writer.writeheader()
                    writer.writerow(row)
                print(f"Trial {run} | {w} worker(s) | transform {row['transform_seconds']:.3f}s | load {row['load_seconds']:.3f}s | total {row['total_seconds']:.3f}s | {row['total_rps']:,.2f} total rows/s | verified PASS", flush=True)
    for label, key in [('Transformation', 'transform_rps'), ('End-to-end', 'total_rps')]:
        a, b = (statistics.median(r[key] for r in results if r['workers'] == w) for w in (1, 2))
        print(f'{label} median: 1 worker {a:,.2f} rows/s | 2 workers {b:,.2f} rows/s | change {100*(b/a-1):+.2f}%', flush=True)
    print('All trials verified exact expected destination values, IDs and batch counts. No rejected rows expected.', flush=True)
    print(f'Raw trials: {output}', flush=True)
    print('Separate legacy-date workload, not the original Q1 benchmark. The 25% Q1 target remains future work.', flush=True)
    return results

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rows', type=int, default=100000)
    p.add_argument('--runs', type=int, default=5)
    p.add_argument('--output', type=Path, default=Path('performance-results.csv'))
    args = p.parse_args()
    benchmark(args.rows, args.runs, args.output)

if __name__ == '__main__':
    freeze_support()
    main()
