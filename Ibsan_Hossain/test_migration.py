import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from migration_app import generate_rows, run_migration


class MigrationTests(unittest.TestCase):
    def test_normal_end_to_end(self):
        rows = generate_rows(1000)
        with tempfile.TemporaryDirectory() as td:
            result = run_migration(
                rows,
                workers=2,
                db_path=Path(td) / "normal.db",
                run_id="TEST-NORMAL",
                quiet=True,
            )
        self.assertEqual(result["summary"], {
            "total": 1000,
            "loaded": 1000,
            "rejected": 0,
            "missing": 0,
            "duplicate": 0,
            "mismatch": 0,
        })

    def test_failure_after_row_37_rolls_back_then_retries(self):
        rows = generate_rows(1000)
        with tempfile.TemporaryDirectory() as td:
            result = run_migration(
                rows,
                workers=2,
                db_path=Path(td) / "adverse.db",
                run_id="TEST-ADVERSE",
                fail_batch="B0004",
                fail_after=37,
                retry_failed=True,
                quiet=True,
            )
        self.assertIsNotNone(result["failure_observation"])
        self.assertEqual(result["failure_observation"]["rows_after_rollback"], 0)
        self.assertEqual(result["summary"]["loaded"], 1000)
        self.assertEqual(result["summary"]["missing"], 0)
        self.assertEqual(result["summary"]["duplicate"], 0)
        self.assertEqual(result["summary"]["mismatch"], 0)


if __name__ == "__main__":
    unittest.main()
