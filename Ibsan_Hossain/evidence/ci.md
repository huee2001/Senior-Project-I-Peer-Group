# GitHub Actions CI evidence

The repository includes [`.github/workflows/ibsan-migration-ci.yml`](../../.github/workflows/ibsan-migration-ci.yml), which runs from `Ibsan_Hossain`:

```text
python -m unittest discover -s tests -v
```

Local verification of that exact command passed. Source SHA-256: `011326c9cb95dcd15744e60f300cf89d6aa8483635d0e4366864d7261387f0fb`.

## Recorded local test output

```text
test_failure_after_row_37_rolls_back_then_retries (test_migration.MigrationTests.test_failure_after_row_37_rolls_back_then_retries) ... ok
test_normal_end_to_end (test_migration.MigrationTests.test_normal_end_to_end) ... ok

----------------------------------------------------------------------
Ran 2 tests in 2.343s

OK
```

## Clean-package recheck

The same command was rerun after consolidating the evidence files.

```text
test_failure_after_row_37_rolls_back_then_retries (test_migration.MigrationTests.test_failure_after_row_37_rolls_back_then_retries) ... ok
test_normal_end_to_end (test_migration.MigrationTests.test_normal_end_to_end) ... ok

----------------------------------------------------------------------
Ran 2 tests in 2.069s

OK
```

**GitHub Actions status:** pending first repository push of the Assignment 5 files.

After the first GitHub Actions run completes, replace the three lines below with the actual values before the final Assignment 5 submission:

- Commit/revision: `PENDING`
- Workflow result: `PENDING`
- Run URL or screenshot reference: `PENDING`

Do not label this as a successful CI check until the configured GitHub Actions job has actually run.
