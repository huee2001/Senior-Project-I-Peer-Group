# Benchmark evidence

- Code snapshot SHA-256: `011326c9cb95dcd15744e60f300cf89d6aa8483635d0e4366864d7261387f0fb`
- Command: `python src/migration_app.py benchmark --rows 100000 --runs 5 --output evidence/benchmark.csv`
- Workload: same 100,000 generated employee rows; 100-row batches; fixed mapping; fresh SQLite database each trial.
- Baseline: one worker process.
- Candidate: two worker processes.
- Runs: five per worker count.
- Unit: records per second, measured from before worker transformation starts until final batch persistence and reconciliation complete.
- One-worker median: 33,438.24 records/s.
- Two-worker median: 32,601.45 records/s.
- Observed change: -2.50%.
- Result: the proposed +25% target was **not met** in this walking skeleton.
- Interpretation: with this simple mapping and serialized SQLite writes, process startup/IPC and serialized coordinator persistence are possible explanations for the result; their individual costs were not measured. This is a negative result, not evidence that two workers are universally slower.
- Raw data: [benchmark.csv](benchmark.csv)

## Recorded environment

```text
python=3.13.5
implementation=CPython
os=Linux 6.18.64
machine=x86_64
cpu_count=5
sqlite=3.46.1
```

## Original console summary

```text
one_worker_median_rps: 33438.24
two_worker_median_rps: 32601.45
percent_change: -2.50%
raw_csv: evidence/benchmark.csv
```
