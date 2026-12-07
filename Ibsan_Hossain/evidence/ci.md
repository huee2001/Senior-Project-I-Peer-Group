# Continuous Integration Evidence

- Date: December 7, 2026
- Workflow: Ibsan migration-ci
- Branch: main
- Commit/revision: `413234748f106ec7952e8ab38c6516e744aaf18c`
- Result: PASS
- Environment: GitHub Actions, Python 3.13
- [GitHub Actions run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/47931704578)

## Test command

```bash
python -m unittest discover -s tests -v
```

## Actual test output

```text
test_failure_after_row_37_rolls_back_then_retries (test_migration.MigrationTests.test_failure_after_row_37_rolls_back_then_retries) ... ok
test_normal_end_to_end (test_migration.MigrationTests.test_normal_end_to_end) ... ok

Ran 2 tests in 0.486s

OK
```

## Finding

Both automated tests passed. The normal migration completed successfully, and the controlled failure after row 37 rolled back before a successful retry. This supports C1 and C2 within the current SQLite prototype. PostgreSQL and production-level recovery remain untested.
