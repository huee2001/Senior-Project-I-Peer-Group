import argparse
import concurrent.futures
import json
import re
import time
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
    found = []

    for canonical, names in SUPPORTED_EVENTS.items():
        for name in names:
            if normalize_text(name) in normalized:
                found.append(canonical)
                break

    found = list(dict.fromkeys(found))

    if len(found) > 1:
        return {"status": "ambiguous_input", "event": None}

    if len(found) == 1:
        return {"status": "ok", "event": found[0]}

    if re.search(r"\\bhurricane\\s+[a-z]+\\b", normalized):
        return {"status": "unsupported_event", "event": None}

    return {"status": "unsupported_input", "event": None}

def load_records(source_id):
    with SOURCE_FILES[source_id].open("r", encoding="utf-8") as file:
        return json.load(file)

def search_source(source_id, event_name, simulated_delay_ms=0):
    if simulated_delay_ms > 0:
        time.sleep(simulated_delay_ms / 1000.0)

    records = load_records(source_id)
    matches = [r for r in records if r["event_name"] == event_name]

    return {
        "source_id": source_id,
        "status": "available",
        "match_count": len(matches),
        "records": matches,
        "error_message": None,
    }

def search_event(query, slow_source=None, delay_ms=700):
    request_id = f"REQ-{int(time.time() * 1000)}"

    if not query.strip():
        return {
            "request_id": request_id,
            "status": "invalid_input",
            "message": "Please enter a disaster event question.",
        }

    interpretation = identify_event(query)
    if interpretation["status"] != "ok":
        messages = {
            "ambiguous_input": "Please select one disaster event to search.",
            "unsupported_event": "That disaster event is not supported by this prototype.",
            "unsupported_input": "Please name a supported disaster event.",
        }
        return {
            "request_id": request_id,
            "status": interpretation["status"],
            "message": messages[interpretation["status"]],
        }

    event_name = interpretation["event"]
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=len(SOURCE_FILES))
    futures = {}

    for source_id in SOURCE_FILES:
        source_delay = delay_ms if source_id == slow_source else 0
        futures[source_id] = executor.submit(
            search_source, source_id, event_name, source_delay
        )

    source_results = []
    for source_id, future in futures.items():
        try:
            result = future.result(timeout=SOURCE_TIMEOUT_SECONDS)
        except concurrent.futures.TimeoutError:
            result = {
                "source_id": source_id,
                "status": "unavailable",
                "match_count": None,
                "records": [],
                "error_message": "Source timed out",
            }
        source_results.append(result)

    executor.shutdown(wait=False, cancel_futures=True)

    combined_records = []
    seen_keys = set()
    rejected_records = 0

    for source_result in source_results:
        if source_result["status"] != "available":
            continue

        for record in source_result["records"]:
            if record["source_id"] != source_result["source_id"]:
                rejected_records += 1
                continue

            key = f'{record["source_id"]}:{record["record_id"]}'
            if key not in seen_keys:
                seen_keys.add(key)
                combined_records.append(record)

    partial = any(r["status"] == "unavailable" for r in source_results)
    message = None
    if partial:
        unavailable = [r["source_id"] for r in source_results if r["status"] == "unavailable"]
        message = f'Results are partial because {", ".join(unavailable)} was unavailable.'

    return {
        "request_id": request_id,
        "status": "ok",
        "event_name": event_name,
        "results": combined_records,
        "source_results": source_results,
        "partial": partial,
        "rejected_records": rejected_records,
        "message": message,
    }

def print_human_readable(response):
    if response.get("status") != "ok":
        print(f'Status: {response["status"]}')
        print(response["message"])
        return

    print(f'Event: {response["event_name"]}')
    print()

    for source in response["source_results"]:
        if source["status"] == "available":
            print(f'{source["source_id"]}: {source["match_count"]} matches')
        else:
            print(f'{source["source_id"]}: unavailable')

    print()
    print(f'Partial: {"yes" if response["partial"] else "no"}')
    if response["message"]:
        print(response["message"])

    print()
    print(f'Results ({len(response["results"])}):')
    for record in response["results"]:
        print(
            f'- {record["title"]} | '
            f'{record["source_id"]}:{record["record_id"]} | '
            f'{record["date"] or "date unavailable"}'
        )

def main():
    parser = argparse.ArgumentParser(description="Plain-language disaster archive search prototype")
    parser.add_argument("query", help="Event-focused disaster search question")
    parser.add_argument("--slow-source", choices=list(SOURCE_FILES.keys()),
                        help="Simulate one source responding after the timeout")
    parser.add_argument("--delay-ms", type=int, default=700,
                        help="Simulated source delay in milliseconds (default: 700)")
    parser.add_argument("--json", action="store_true",
                        help="Print the full response as JSON")
    args = parser.parse_args()

    started = time.perf_counter()
    response = search_event(args.query, slow_source=args.slow_source, delay_ms=args.delay_ms)
    elapsed_ms = (time.perf_counter() - started) * 1000

    if args.json:
        print(json.dumps(response, indent=2))
    else:
        print_human_readable(response)
        print()
        print(f"Elapsed: {elapsed_ms:.2f} ms")

if __name__ == "__main__":
    main()
