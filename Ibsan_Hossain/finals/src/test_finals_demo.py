"""Reproducible local checks for the finals demonstration (not hosted CI)."""
import csv
import tempfile
import unittest
from pathlib import Path
from finals_demo import DEFAULT_INPUT, load_input, run_demo
from migration_app import db_session, split_batches, transform_batch, process_transformed_batch


class FinalsTests(unittest.TestCase):
    def test_normal(self):
        with tempfile.TemporaryDirectory() as td:
            r = run_demo('normal', output_dir=td, emit=lambda _: None)
            self.assertEqual(r['summary']['loaded'], 1000)
            self.assertEqual(r['summary']['completed_batches'], 10)
            self.assertEqual(len(r['worker_pids']), 2)
            self.assertTrue(r['summary']['verified'])
            with db_session(r['database']) as conn:
                self.assertEqual(conn.execute("SELECT first_name,last_name,start_date FROM employees WHERE employee_id='E000001'").fetchone(), ('First1','Last1','2021-01-01'))

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            r = run_demo('rollback', output_dir=td, emit=lambda _: None)
            self.assertEqual(r['observation']['rows_after_rollback'], 0)
            self.assertEqual(r['observation']['rejected_after_rollback'], 0)
            self.assertEqual(r['observation']['retry']['loaded_count'], 100)
            self.assertFalse(r['observation']['retry']['reused_saved_result'])
            self.assertEqual(r['summary']['loaded'], 1000)
            self.assertTrue(r['summary']['verified'])

    def test_lost_reply_and_conflicting_payload(self):
        with tempfile.TemporaryDirectory() as td:
            r = run_demo('lost-reply', output_dir=td, emit=lambda _: None)
            o = r['observation']
            self.assertEqual((o['rows_before_replay'], o['rows_after_replay']), (100, 100))
            self.assertTrue(o['unchanged'])
            self.assertEqual(o['replay'], {'status':'completed','batch_id':'B0004','loaded_count':100,'rejected_count':0,'reused_saved_result':True})
            self.assertTrue(r['summary']['verified'])
            bid, rows = split_batches(load_input(DEFAULT_INPUT))[3]
            rows[0]['full_name'] = 'Changed Name'
            conflict = process_transformed_batch(r['database'], 'R001', transform_batch((bid, rows)), len(rows))
            self.assertEqual(conflict, {'status':'batch_identity_conflict','batch_id':'B0004'})
            with db_session(r['database']) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM employees WHERE batch_id='B0004'").fetchone()[0], 100)

    def test_invalid_name_rejection_and_duplicate_input(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / 'sample.csv'
            rows = [{'employee_number':'E1','full_name':'Ava Chen','hire_date':'2021-05-10'}, {'employee_number':'E2','full_name':'Cher','hire_date':'2022-04-18'}]
            def write(data):
                with f.open('w', newline='', encoding='utf-8') as out:
                    w = csv.DictWriter(out, fieldnames=list(rows[0])); w.writeheader(); w.writerows(data)
            write(rows)
            r = run_demo('normal', f, workers=1, output_dir=td, emit=lambda _: None)
            self.assertTrue(r['summary']['verified'])
            self.assertEqual((r['summary']['loaded'],r['summary']['rejected']), (1,1))
            write([rows[0],rows[0]])
            with self.assertRaisesRegex(ValueError,'Duplicate'):
                load_input(f)

if __name__ == '__main__':
    unittest.main()
