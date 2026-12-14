
# Plain-Language Disaster Archive Search — Design 6

**Author:** Raed Jaber · CSC 59866 Senior Project I · A08

This is the bounded Python command-line prototype, not a browser application or a live archive search. NOAA, FEMA and NHC labels refer to three synthetic JSON fixture files, with illustrative dates and `example.org` placeholder URLs. The search supports six configured events and the alias `Superstorm Sandy`. It retains provenance, distinguishes unavailable from zero matches, returns partial results after source failure, and rejects invalid/duplicate records.

## 1. Setup

Use Python 3.10 or newer (Design 6 observed with Python 3.13.5 and 3.14.10); no third-party packages, database or API keys. From the repository root in PowerShell or Bash:

```bash
cd "Raed/A08_Assignment1_DESIGN_package/design 5 codes"
python --version
```

Required files: `disaster_search.py`, `test_disaster_search.py`, `benchmark_search.py`, and `data/noaa_records.json`, `data/fema_records.json`, `data/nhc_records.json`. The application resolves fixture paths relative to its Python file. The working directory above is required for the simple unittest import command. Windows users can use `py` if `python` is not recognized.

## 2. Normal and adverse walkthrough

```bash
python disaster_search.py "What information is available about Hurricane Sandy?"
python disaster_search.py "What information is available about Hurricane Sandy?" --slow-source FEMA --delay-ms 700
```

| Expected | Normal | Adverse |
| --- | --- | --- |
| NOAA | 4, N001–N004 | 4, N001–N004 |
| FEMA | 3, F001–F003 | Unavailable, null count |
| NHC | 3, H001–H003 | 3, H001–H003 |
| Results | 10 | 7 |
| Partial | no | yes |

The simulated 700 ms delay exceeds the shared 500 ms source-search deadline. The adverse message names FEMA. Retry without flags to recover; the original fixtures are read-only. Timings vary. Running workers may finish later than the returned response; process exit can take longer.

To inspect full source statuses, counts, request UUID, URLs and diagnostics, use:

```bash
python disaster_search.py "What information is available about Hurricane Sandy?" --json
python disaster_search.py "Hurricane Sandy and Hurricane Katrina" --json
python disaster_search.py "Hurricane Maria" --json
```

The last two return `ambiguous_input` and `unsupported_event` respectively. Only known full names and configured aliases are recognized; not general natural-language understanding. The CLI exit code is not a domain-status contract: inspect the response `status`.

## 3. Automated tests and CI

```bash
python -m unittest -v test_disaster_search
```

Expected: 10 tests, `OK`. Tests check normal and delayed FEMA CLI JSON responses, exact record keys, source attribution/status, unchanged fixtures, invalid/ambiguous/unknown input, missing and malformed sources, recovery, all unavailable versus clean zero matches, duplicate/misattributed records, shared deadline behavior and eight concurrent request IDs. Fault injection uses temporary copies. No need to delete original data to demonstrate failure.

The [repository-root workflow](../../../.github/workflows/raed-design5-ci.yml) runs the suite with Python 3.14 on Ubuntu; its retained name is `Raed Design 5 CI`. The [actual Design 6 run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/49383874868) passed 10 tests in 1.380 s on Python 3.14.10. The initial Design 5 failure was a wrong working directory, corrected in the workflow. The existing action-version deprecation warning remains a maintenance issue. CI does not run the benchmark.

## 4. Benchmark and tested revision

```bash
python benchmark_search.py
```

The same 20 questions run with all sources available (baseline) and FEMA delayed (comparison). The corpus contains 30 synthetic records. The script reports environment, file SHA-256, exact record/status correctness and response times. The Design 6 independent Linux run observed 20/20 correct in both conditions, average 1.04 ms normal and 501.33 ms adverse. Q1's local numerical target is 19/20 correct within 2 seconds. Measurement excludes CLI startup, rendering, worker completion after response and live network activity; no production or browser performance guarantee.

Tested code commit: [ba11d2db631bd3434aeb947c5e7ec1029c93950c](https://github.com/huee2001/Senior-Project-I-Peer-Group/commit/ba11d2db631bd3434aeb947c5e7ec1029c93950c). All six tested file blob hashes match this revision; [manifest](evidence/design6/revision.txt). The new measurements are from an AI-assisted Linux environment, not the author's earlier Windows machine. The hosted CI is independent. A later documentation-only commit may have a different SHA.

## 5. Evidence and reproduction

Keep original Design 5 evidence unchanged. New output files are under `evidence/design6/`:

- [Normal](evidence/design6/normal-test.txt), [adverse](evidence/design6/adverse-test.txt), [automated tests](evidence/design6/automated-tests.txt), [benchmark](evidence/design6/benchmark.txt), [CI excerpt](evidence/design6/github-ci.txt), [revision manifest](evidence/design6/revision.txt).
- Historical [normal](evidence/normal-test.txt), [adverse](evidence/adverse-test.txt), [automated tests](evidence/automated-tests.txt), [benchmark](evidence/benchmark.txt), and [earlier feasibility](../evidence/feasibility-rule-based.txt).

To save a new reproduction separately in Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force .\evidence\reproduction
python .\disaster_search.py "What information is available about Hurricane Sandy?" | Tee-Object -FilePath .\evidence\reproduction\normal-test.txt
python .\disaster_search.py "What information is available about Hurricane Sandy?" --slow-source FEMA --delay-ms 700 | Tee-Object -FilePath .\evidence\reproduction\adverse-test.txt
cmd /c "python -m unittest -v test_disaster_search 2>&1" | Tee-Object -FilePath .\evidence\reproduction\automated-tests.txt
python .\benchmark_search.py | Tee-Object -FilePath .\evidence\reproduction\benchmark.txt
```

For Bash on Linux/macOS use `mkdir -p evidence/reproduction` and pipe each command to `tee evidence/reproduction/<filename>.txt`; redirect test stderr with `2>&1`. Record the Git commit with `git rev-parse HEAD` if using a checkout. Do not replace historical evidence.

## 6. Diagnosis, recovery and known limits

| Symptom | Action |
| --- | --- |
| Module/script not found | Open the folder containing Python scripts; check exact case and names. Check CI working directory. |
| Source unavailable (file error) | Restore the valid JSON fixture from the tested revision and verify hash; retry. Never interpret unavailable as zero matches. |
| Source unavailable (timeout) | Remove artificial delay flags and retry. |
| Rejected record warning | Inspect JSON and correct source mapping/fields; verify T2. Do not silently relabel. |
| Unsupported or ambiguous input | Ask about one configured full event name or alias. |
| Unexpected error | Record the reproduction and inspect local traceback; restore known-good revision; rerun tests. |

Known limitations: local synthetic corpus only; no browser, live integration, general unknown-event detection, full URL/date validation, cancellation of running threads, unexpected-worker exception recovery or production resource/security guarantees. The shared deadline bounds result collection rather than entire process exit. Future work is to validate a real archive contract, implement a dedicated adapter, build a browser interface and measure real user-visible response behavior.

See [DESIGN.md](../DESIGN.md) for the final twelve sections, requirements, diagrams, feedback response, maintenance change analysis and Semester II milestones.
