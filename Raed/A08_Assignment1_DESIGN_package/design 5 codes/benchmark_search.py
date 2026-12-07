import hashlib
import os
import platform
import statistics
import sys
import time
from pathlib import Path

from disaster_search import search_event

# Fixed workload and independently specified expected fixture IDs.
QUERIES = [
    ("What information is available about Hurricane Sandy?", "Hurricane Sandy"),
    ("Show me reports about Hurricane Sandy.", "Hurricane Sandy"),
    ("Find records about Superstorm Sandy.", "Hurricane Sandy"),
    ("What studies mention HURRICANE SANDY?", "Hurricane Sandy"),
    ("What records exist for Hurricane Katrina?", "Hurricane Katrina"),
    ("Find information about Hurricane Katrina.", "Hurricane Katrina"),
    ("Show me Hurricane Katrina reports.", "Hurricane Katrina"),
    ("Show me records for Hurricane Harvey.", "Hurricane Harvey"),
    ("What information is available on Hurricane Harvey?", "Hurricane Harvey"),
    ("Find Hurricane Harvey reports.", "Hurricane Harvey"),
    ("Find reports about Hurricane Ian.", "Hurricane Ian"),
    ("What records are available for Hurricane Ian?", "Hurricane Ian"),
    ("Show me Hurricane Ian information.", "Hurricane Ian"),
    ("I need reports about the Camp Fire.", "Camp Fire"),
    ("What information is available about the Camp Fire?", "Camp Fire"),
    ("Find Camp Fire records.", "Camp Fire"),
    ("What studies mention the Northridge earthquake?", "Northridge earthquake"),
    ("Find records about the Northridge earthquake.", "Northridge earthquake"),
    ("Show me Northridge earthquake reports.", "Northridge earthquake"),
    ("Find information about   Hurricane Sandy.", "Hurricane Sandy"),
]

EXPECTED = {
    "Hurricane Sandy": {"NOAA": ["N001", "N002", "N003", "N004"], "FEMA": ["F001", "F002", "F003"], "NHC": ["H001", "H002", "H003"]},
    "Hurricane Katrina": {"NOAA": ["N005", "N006"], "FEMA": ["F004", "F005"], "NHC": ["H004", "H005"]},
    "Hurricane Harvey": {"NOAA": ["N007"], "FEMA": ["F006", "F007"], "NHC": ["H006"]},
    "Hurricane Ian": {"NOAA": ["N008"], "FEMA": ["F008"], "NHC": ["H007"]},
    "Camp Fire": {"NOAA": ["N009"], "FEMA": ["F009"], "NHC": ["H008", "H009"]},
    "Northridge earthquake": {"NOAA": ["N010"], "FEMA": ["F010"], "NHC": ["H010"]},
}


def correct(response, event, slow_source):
    expected = EXPECTED[event]
    expected_keys = {(source, rid) for source, ids in expected.items()
                     if source != slow_source for rid in ids}
    records = response.get("results", [])
    keys = [(r["source_id"], r["record_id"]) for r in records]
    sources = {s["source_id"]: s for s in response.get("source_results", [])}
    if (response.get("status") != "ok" or response.get("event_name") != event
            or response.get("partial") != bool(slow_source)
            or set(keys) != expected_keys or len(keys) != len(expected_keys)
            or any(r.get("event_name") != event for r in records)
            or set(sources) != set(expected)):
        return False
    for source, ids in expected.items():
        result = sources[source]
        if source == slow_source:
            if result["status"] != "unavailable" or result["match_count"] is not None or result["records"]:
                return False
        elif (result["status"] != "available" or result["match_count"] != len(ids)
              or {(r["source_id"], r["record_id"]) for r in result["records"]} != {(source, rid) for rid in ids}
              or len(result["records"]) != len(ids)):
            return False
    return True


def run(label, slow_source=None):
    print(f"\n{label}")
    times = []
    passed = 0
    within = 0
    for i, (query, event) in enumerate(QUERIES, 1):
        start = time.perf_counter()
        try:
            response = search_event(query, slow_source=slow_source, delay_ms=700)
            elapsed = (time.perf_counter() - start) * 1000
            ok = correct(response, event, slow_source)
            times.append(elapsed)
            passed += int(ok)
            within += int(ok and elapsed <= 2000)
            print(f"Q{i:02d} | {query} | {elapsed:.2f} ms | {'PASS' if ok else 'FAIL'} | {len(response.get('results', []))} records")
        except Exception as exc:
            print(f"Q{i:02d} | {query} | ERROR: {type(exc).__name__}: {exc}")
    print(f"Completed: {len(times)}/{len(QUERIES)}")
    print(f"Correct: {passed}/{len(QUERIES)}")
    print(f"Unsuccessful outcomes: {len(QUERIES) - passed}")
    print(f"Correct within 2000 ms: {within}/{len(QUERIES)}")
    if times:
        print(f"Minimum: {min(times):.2f} ms")
        print(f"Maximum: {max(times):.2f} ms")
        print(f"Mean: {statistics.mean(times):.2f} ms")
        print(f"Median: {statistics.median(times):.2f} ms")
    return times, passed, within


if __name__ == "__main__":
    print("DISASTER SEARCH BENCHMARK")
    print(f"Environment: {platform.platform()}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Logical CPUs: {os.cpu_count()}")
    print("Workload: same 20 queries in each condition; 3 synthetic JSON fixtures, 30 records")
    print("Timing: perf_counter, search_event call to returned response, milliseconds")
    print("Excludes CLI startup, rendering, and any background worker completion after return.")
    print("Order: normal baseline first, delayed FEMA second; no separate warmup.")
    base = Path(__file__).resolve().parent
    for relative in ("disaster_search.py", "benchmark_search.py", "data/noaa_records.json", "data/fema_records.json", "data/nhc_records.json"):
        print(f"SHA256 {relative}: {hashlib.sha256((base / relative).read_bytes()).hexdigest()}")
    normal, _, _ = run("BASELINE: all sources available, no artificial delay")
    adverse, _, _ = run("ADVERSE: FEMA artificially delayed 700 ms; configured timeout 500 ms", "FEMA")
    if normal and adverse:
        print(f"\nDifference in mean response time: {statistics.mean(adverse) - statistics.mean(normal):.2f} ms")
    print("Q1 applies only to the normal baseline. This is a local fixture benchmark, not live archive performance.")
