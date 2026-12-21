"""Bounded disaster-archive search prototype, Design 6.

All configured sources are local synthetic fixtures, not live archives.
"""
import argparse
import concurrent.futures
import json
import re
import time
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SOURCE_FILES = {
    "NOAA": DATA_DIR / "noaa_records.json",
    "FEMA": DATA_DIR / "fema_records.json",
    "NHC": DATA_DIR / "nhc_records.json",
}
SUPPORTED_EVENTS = {
    "Hurricane Sandy": ["Hurricane Sandy", "Superstorm Sandy"],
    "Hurricane Katrina": ["Hurricane Katrina"],
    "Hurricane Harvey": ["Hurricane Harvey"],
    "Hurricane Ian": ["Hurricane Ian"],
    "Camp Fire": ["Camp Fire"],
    "Northridge earthquake": ["Northridge earthquake"],
}
SOURCE_TIMEOUT_SECONDS = 0.5


def normalize_text(text):
    return " ".join(text.lower().split())


def identify_event(query):
    normalized = normalize_text(query)
    found = [canonical for canonical, names in SUPPORTED_EVENTS.items()
             if any(re.search(r"(?<!\w)" + re.escape(normalize_text(name)) + r"(?!\w)",
                              normalized) for name in names)]
    if len(found) > 1:
        return {"status": "ambiguous_input", "event": None}
    if len(found) == 1:
        return {"status": "ok", "event": found[0]}
    # Limited heuristic, not a general unknown-disaster classifier.
    if re.search(r"\bhurricane\s+[a-z]+\b", normalized):
        return {"status": "unsupported_event", "event": None}
    return {"status": "unsupported_input", "event": None}


def unavailable(source_id, reason):
    return {"source_id": source_id, "status": "unavailable", "match_count": None,
            "records": [], "error_message": reason, "rejected_records": 0,
            "duplicate_records": 0}


def load_records(source_id):
    with SOURCE_FILES[source_id].open("r", encoding="utf-8") as file:
        records = json.load(file)
    if not isinstance(records, list):
        raise ValueError("Expected a JSON array")
    return records


def valid_record(record, source_id):
    if not isinstance(record, dict):
        return False
    required = ("record_id", "event_name", "title", "source_id", "url")
    return (all(isinstance(record.get(field), str) and record[field].strip()
                for field in required)
            and record["source_id"] == source_id
            and record["url"].startswith(("https://", "http://"))
            and (record.get("date") is None or isinstance(record["date"], str)))


def search_source(source_id, event_name, simulated_delay_ms=0):
    if simulated_delay_ms > 0:
        time.sleep(simulated_delay_ms / 1000.0)
    try:
        records = load_records(source_id)
    except (OSError, ValueError) as exc:
        # Avoid exposing local paths or full exception details to the caller.
        return unavailable(source_id, f"Source data could not be read ({type(exc).__name__})")
    matches = []
    seen = set()
    rejected = duplicates = 0
    for record in records:
        if not valid_record(record, source_id):
            rejected += 1
            continue
        if record["event_name"] != event_name:
            continue
        key = (source_id, record["record_id"])
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        matches.append({**record, "date": record.get("date")})
    return {"source_id": source_id, "status": "available", "match_count": len(matches),
            "records": matches, "error_message": None, "rejected_records": rejected,
            "duplicate_records": duplicates}


def timed_search(source_id, event_name, delay_ms):
    result = search_source(source_id, event_name, delay_ms)
    return time.monotonic(), result


def search_event(query, slow_source=None, delay_ms=700):
    request_id = f"REQ-{uuid.uuid4()}"
    if not isinstance(query, str) or not query.strip():
        return {"request_id": request_id, "status": "invalid_input",
                "message": "Please enter a disaster event question."}
    interpretation = identify_event(query)
    if interpretation["status"] != "ok":
        messages = {
            "ambiguous_input": "Please select one disaster event to search.",
            "unsupported_event": "That disaster event is not supported by this prototype.",
            "unsupported_input": "Please name a supported disaster event.",
        }
        return {"request_id": request_id, "status": interpretation["status"],
                "message": messages[interpretation["status"]]}

    event_name = interpretation["event"]
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=len(SOURCE_FILES))
    futures = {}
    # A single monotonic deadline for the source-search phase, not one wait per future.
    deadline = time.monotonic() + SOURCE_TIMEOUT_SECONDS
    try:
        for source_id in SOURCE_FILES:
            futures[source_id] = executor.submit(timed_search, source_id, event_name,
                                                 delay_ms if source_id == slow_source else 0)
        done, _ = concurrent.futures.wait(futures.values(), timeout=max(0, deadline - time.monotonic()))
        source_results = []
        for source_id, future in futures.items():
            if future not in done:
                result = unavailable(source_id, "Source timed out")
            else:
                finished, result = future.result()
                if finished > deadline:
                    result = unavailable(source_id, "Source timed out")
            source_results.append(result)
    finally:
        # Running threads cannot be forcibly cancelled. Their late results are ignored.
        executor.shutdown(wait=False, cancel_futures=True)

    combined_records = [record for source in source_results for record in source["records"]]
    missing = [source["source_id"] for source in source_results if source["status"] == "unavailable"]
    rejected = sum(source["rejected_records"] for source in source_results)
    duplicates = sum(source["duplicate_records"] for source in source_results)
    partial = bool(missing or rejected)
    status = "ok"
    notices = []
    if len(missing) == len(source_results):
        status = "search_unavailable"
        notices.append("No configured source could be searched. Please retry after recovery.")
    elif missing:
        verb = "was" if len(missing) == 1 else "were"
        notices.append(f'Results are partial because {", ".join(missing)} {verb} unavailable.')
    if rejected:
        notices.append(f"Warning: {rejected} invalid source record(s) rejected; coverage is incomplete.")
    if not combined_records and not partial:
        status = "no_results"
        notices.append("No matching records in the configured sources.")
    elif not combined_records and status == "ok":
        notices.append("No validated matches from responding sources; complete coverage is unknown.")
    return {"request_id": request_id, "status": status, "event_name": event_name,
            "results": combined_records, "source_results": source_results, "partial": partial,
            "rejected_records": rejected, "duplicate_records": duplicates,
            "message": " ".join(notices) or None}


def print_human_readable(response):
    if "event_name" not in response:
        print(f'Status: {response["status"]}')
        print(response["message"])
        return
    print(f'Event: {response["event_name"]}')
    if response["status"] != "ok":
        print(f'Status: {response["status"]}')
    print()
    for source in response["source_results"]:
        if source["status"] == "available":
            print(f'{source["source_id"]}: {source["match_count"]} matches')
        else:
            print(f'{source["source_id"]}: unavailable ({source["error_message"]})')
    print(f'\nPartial: {"yes" if response["partial"] else "no"}')
    if response["message"]:
        print(response["message"])
    print(f'\nResults ({len(response["results"])}):')
    for record in response["results"]:
        print(f'- {record["title"]} | {record["source_id"]}:{record["record_id"]} | '
              f'{record["date"] or "date unavailable"} | {record["url"]}')


def main():
    parser = argparse.ArgumentParser(description="Disaster archive search (synthetic fixtures)")
    parser.add_argument("query", help="Event-focused disaster search question")
    parser.add_argument("--slow-source", choices=list(SOURCE_FILES))
    parser.add_argument("--delay-ms", type=int, default=700)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.delay_ms < 0:
        parser.error("--delay-ms must be nonnegative")
    started = time.perf_counter()
    response = search_event(args.query, slow_source=args.slow_source, delay_ms=args.delay_ms)
    elapsed_ms = (time.perf_counter() - started) * 1000
    if args.json:
        print(json.dumps(response, indent=2))
    else:
        print("Data: synthetic local fixtures; not live archive records.")
        print_human_readable(response)
        print(f"\nElapsed: {elapsed_ms:.2f} ms")


if __name__ == "__main__":
    main()
