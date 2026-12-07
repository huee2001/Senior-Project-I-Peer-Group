"""Automated checks for the Design 5 command-line walking skeleton."""
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUERY = "What information is available about Hurricane Sandy?"
EXPECTED = {
    "NOAA": {"N001", "N002", "N003", "N004"},
    "FEMA": {"F001", "F002", "F003"},
    "NHC": {"H001", "H002", "H003"},
}


def fixture_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / "data").glob("*_records.json")}


class SearchTests(unittest.TestCase):
    def check_search(self, slow_source=None):
        before = fixture_hashes()
        self.assertEqual(len(before), 3)
        command = [sys.executable, str(ROOT / "disaster_search.py"), QUERY, "--json"]
        if slow_source:
            command += ["--slow-source", slow_source, "--delay-ms", "700"]
        run = subprocess.run(command, cwd=ROOT, capture_output=True,
                             text=True, encoding="utf-8", timeout=10, check=True)
        response = json.loads(run.stdout)
        self.assertEqual(response["status"], "ok")
        self.assertEqual(response["event_name"], "Hurricane Sandy")
        self.assertEqual(response["partial"], bool(slow_source))
        expected_keys = {(source, rid) for source, ids in EXPECTED.items()
                         if source != slow_source for rid in ids}
        actual_keys = [(r["source_id"], r["record_id"]) for r in response["results"]]
        self.assertEqual(set(actual_keys), expected_keys)
        self.assertEqual(len(actual_keys), len(expected_keys))
        self.assertTrue(all(r["event_name"] == "Hurricane Sandy" for r in response["results"]))
        source_results = response["source_results"]
        self.assertEqual(len(source_results), 3)
        sources = {s["source_id"]: s for s in source_results}
        self.assertEqual(set(sources), set(EXPECTED))
        for source, ids in EXPECTED.items():
            result = sources[source]
            if source == slow_source:
                self.assertEqual(result["status"], "unavailable")
                self.assertIsNone(result["match_count"])
                self.assertEqual(result["records"], [])
                self.assertIn("timed out", result["error_message"])
            else:
                self.assertEqual(result["status"], "available")
                self.assertEqual(result["match_count"], len(ids))
                keys = [(r["source_id"], r["record_id"]) for r in result["records"]]
                self.assertEqual(set(keys), {(source, rid) for rid in ids})
                self.assertEqual(len(keys), len(ids))
        if slow_source:
            self.assertIn(slow_source, response["message"])
            self.assertIn("partial", response["message"].lower())
        self.assertEqual(fixture_hashes(), before, "Fixture data changed during search")
        label = "FEMA timeout" if slow_source else "normal search"
        print(f"\n{label}: {len(actual_keys)} expected records; partial={response['partial']}; fixture files unchanged", flush=True)

    def test_normal_search(self):
        self.check_search()

    def test_fema_timeout(self):
        self.check_search("FEMA")


if __name__ == "__main__":
    unittest.main(verbosity=2)
