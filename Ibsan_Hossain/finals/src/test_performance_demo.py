import unittest
from performance_demo import fixture, normalize_date, validated_batch

class LegacyDateTests(unittest.TestCase):
    def test_formats(self):
        for v in ('2024-02-29', '02/29/2024', '29 Feb 2024'):
            self.assertEqual(normalize_date(v), '2024-02-29')

    def test_invalid_calendar_date(self):
        result = validated_batch(('B0001', [dict(employee_number='E1', full_name='A B', hire_date='02/30/2024')]))
        self.assertEqual(result.accepted, [])
        self.assertEqual(result.rejected, [dict(source_id='E1', reason='invalid_hire_date')])

    def test_independent_fixture(self):
        rows, expected = fixture(100)
        result = validated_batch(('B0001', rows))
        self.assertEqual([(r['employee_id'], r['first_name'], r['last_name'], r['start_date'], 'B0001') for r in result.accepted], expected)
        self.assertEqual(result.rejected, [])

if __name__ == '__main__':
    unittest.main()
