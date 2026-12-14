"""Automated checks for the Design 6 command-line walking skeleton."""
import hashlib
import json
import subprocess
import sys
import unittest
import tempfile
import concurrent.futures
from unittest.mock import patch
import disaster_search as ds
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


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.original = fixture_hashes()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = {name: Path(self.temp.name) / path.name for name, path in ds.SOURCE_FILES.items()}
        for name, path in self.paths.items():
            path.write_bytes(ds.SOURCE_FILES[name].read_bytes())
        self.addCleanup(self.assert_fixtures_unchanged)

    def assert_fixtures_unchanged(self):
        self.assertEqual(fixture_hashes(), self.original)

    def search(self, query=QUERY, **kwargs):
        with patch.object(ds, "SOURCE_FILES", self.paths):
            return ds.search_event(query, **kwargs)

    def test_input_boundaries(self):
        for query, status in [("", "invalid_input"), ("What information is available?", "unsupported_input"),
                              ("Hurricane Maria", "unsupported_event"),
                              ("Hurricane Sandy and Hurricane Katrina", "ambiguous_input"),
                              ("Hurricane Sandyville", "unsupported_event")]:
            with self.subTest(query=query):
                self.assertEqual(self.search(query)["status"], status)
        self.assertEqual(self.search("Find Superstorm Sandy")["event_name"], "Hurricane Sandy")

    def test_missing_source_and_recovery(self):
        path = self.paths["FEMA"]
        data = path.read_bytes()
        path.unlink()
        result = self.search()
        self.assertTrue(result["partial"])
        self.assertEqual(len(result["results"]), 7)
        self.assertIsNone(result["source_results"][1]["match_count"])
        path.write_bytes(data)
        self.assertEqual(len(self.search()["results"]), 10)
        self.assertFalse(self.search()["partial"])

    def test_malformed_source(self):
        for raw in ["{bad json", "{}"]:
            with self.subTest(raw=raw):
                self.paths["FEMA"].write_text(raw, encoding="utf-8")
                result = self.search()
                self.assertTrue(result["partial"])
                self.assertEqual(len(result["results"]), 7)
                self.assertEqual(result["source_results"][1]["status"], "unavailable")
                self.assertIsNone(result["source_results"][1]["match_count"])

    def test_all_sources_unavailable(self):
        for path in self.paths.values():
            path.unlink()
        result = self.search()
        self.assertEqual(result["status"], "search_unavailable")
        self.assertTrue(result["partial"])
        self.assertEqual(result["results"], [])
        self.assertTrue(all(s["match_count"] is None for s in result["source_results"]))

    def test_available_zero_matches(self):
        for path in self.paths.values():
            path.write_text("[]", encoding="utf-8")
        result = self.search()
        self.assertEqual(result["status"], "no_results")
        self.assertFalse(result["partial"])
        self.assertTrue(all(s["match_count"] == 0 for s in result["source_results"]))

    def test_attribution_and_duplicates(self):
        path = self.paths["NOAA"]
        records = json.loads(path.read_text(encoding="utf-8"))
        records.extend([dict(records[0]), {**records[0], "source_id": "FEMA", "record_id": "WRONG"},
                        {**records[0], "title": ""}])
        path.write_text(json.dumps(records), encoding="utf-8")
        path = self.paths["FEMA"]
        records = json.loads(path.read_text(encoding="utf-8"))
        records[0]["record_id"] = "N001"  # Same ID, different source: distinct record.
        path.write_text(json.dumps(records), encoding="utf-8")
        result = self.search()
        keys = [(r["source_id"], r["record_id"]) for r in result["results"]]
        self.assertEqual(len(keys), 10)
        self.assertEqual(len(set(keys)), 10)
        self.assertIn(("NOAA", "N001"), keys)
        self.assertIn(("FEMA", "N001"), keys)
        self.assertNotIn(("FEMA", "WRONG"), keys)
        self.assertEqual(result["rejected_records"], 2)
        self.assertEqual(result["duplicate_records"], 1)
        self.assertTrue(result["partial"])
        self.assertEqual(result["source_results"][0]["match_count"], 4)
        self.assertTrue(all(r["source_id"] == "NOAA" for r in result["source_results"][0]["records"]))

    def test_shared_deadline(self):
        # Inject two slow sources. Both must be excluded by a single shared deadline.
        original = ds.search_source
        def delayed(source, event, delay):
            return original(source, event, 800 if source in ("NOAA", "FEMA") else 0)
        with patch.object(ds, "search_source", side_effect=delayed):
            result = ds.search_event(QUERY)
        self.assertEqual([s["status"] for s in result["source_results"]],
                         ["unavailable", "unavailable", "available"])
        self.assertEqual(len(result["results"]), 3)
        self.assertTrue(result["partial"])

    def test_concurrent_request_ids(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(ds.search_event, [QUERY] * 8))
        self.assertEqual(len({r["request_id"] for r in results}), 8)
        self.assertTrue(all(len(r["results"]) == 10 for r in results))


if __name__ == "__main__":
    unittest.main(verbosity=2)
