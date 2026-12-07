
# Plain-Language Disaster Archive Search

**Author:** Raed Jaber  
**Course:** CSC 59866 — Senior Project I  
**Project:** A08 — Discovery Across Independent Research Data Repositories

## 1. Project overview

This prototype allows a researcher to enter one event-focused English question, search three independent simulated sources, and receive combined results with source labels. If FEMA is deliberately delayed beyond the configured timeout, the prototype returns the available NOAA and NHC results and marks the response as partial (F1–F4, C1).

The current implementation is a command-line application, not a web application. The NOAA, FEMA and Natural Hazards Center (NHC) fixtures are synthetic test data, not live archive records. Their example.org URLs are placeholders.

## 2. Requirements and setup

- Python 3.10 or newer (observed benchmark environment: Python 3.14.7 on Windows 11, 12 logical CPUs).
- No third-party packages, API keys, or database required.
- Keep the three JSON files inside `data/` next to the Python scripts.

Open the project folder in VS Code and open a PowerShell terminal. Verify Python:

```powershell
python --version
```

Open `Raed/A08_Assignment1_DESIGN_package/design 5 codes/` as your working directory. It contains:

```text
README.md
disaster_search.py
benchmark_search.py
test_disaster_search.py
data/
    noaa_records.json
    fema_records.json
    nhc_records.json
evidence/
    normal-test.txt
    adverse-test.txt
    benchmark.txt
    automated-tests.txt
```

The earlier design, feasibility script, image and evidence remain one directory above this folder. Only the implementation and fixtures are required for the search.

## 3. Run the normal search (T1)

```powershell
python .\disaster_search.py "What information is available about Hurricane Sandy?"
```

Expected output summary:

```text
Event: Hurricane Sandy
NOAA: 4 matches
FEMA: 3 matches
NHC: 3 matches
Partial: no
Results (10):
```

Expected record IDs: NOAA N001–N004, FEMA F001–F003, and NHC H001–H003. The displayed records include their titles, source IDs, record IDs and dates. Elapsed time varies by run.

To inspect the full response, including URLs, source statuses and match counts:

```powershell
python .\disaster_search.py "What information is available about Hurricane Sandy?" --json
```

## 4. Run the selected adverse test (T3)

```powershell
python .\disaster_search.py "What information is available about Hurricane Sandy?" --slow-source FEMA --delay-ms 700
```

The simulated FEMA delay is 700 ms; the configured wait timeout is 500 ms.

Expected output summary:

```text
NOAA: 4 matches
FEMA: unavailable
NHC: 3 matches
Partial: yes
Results are partial because FEMA was unavailable.
Results (7):
```

Expected IDs: NOAA N001–N004 and NHC H001–H003. FEMA is unavailable, not a zero-match source. Fixture files are read-only during the search. To recover, run the normal command again without the delay flags.

## 5. Run the benchmark (T5)

```powershell
python .\benchmark_search.py
```

The benchmark runs the same 20 supported questions in each of two conditions: all sources available, then FEMA artificially delayed by 700 ms. The workload contains 30 synthetic records (10 per source).

It checks expected record identities and response status and reports correctness, failures, elapsed times in milliseconds, environment information and SHA-256 hashes of the tested files.

Timing begins just before `search_event` and ends when it returns. It excludes CLI startup, rendering and background worker completion after return. There is no separate warmup.

Q1's numerical target is 19 of 20 correct normal responses within 2,000 ms; this measurement does not establish future browser or live-archive performance.

## Automated tests and CI

```powershell
python -m unittest -v test_disaster_search
```

Expected: both normal and FEMA-timeout tests pass. They check exact record IDs, source status, partial flag and unchanged fixture hashes.

The [GitHub workflow](../../../.github/workflows/raed-design5-ci.yml) runs these checks on Ubuntu with Python 3.14.

The first run failed to import the test module due to a wrong working directory; the corrected workflow passed.

[Local test evidence](evidence/automated-tests.txt).

## 6. Save reproduction evidence

Keep the original submitted evidence unchanged. To save a new reproduction run separately in PowerShell:

```powershell
New-Item -ItemType Directory -Force evidence/reproduction
python .\disaster_search.py "What information is available about Hurricane Sandy?" | Tee-Object -FilePath .\evidence\reproduction\normal-test.txt
python .\disaster_search.py "What information is available about Hurricane Sandy?" --slow-source FEMA --delay-ms 700 | Tee-Object -FilePath .\evidence\reproduction\adverse-test.txt
python .\benchmark_search.py | Tee-Object -FilePath .\evidence\reproduction\benchmark.txt
```

Original local evidence (Assignment 5):

- [Normal test](evidence/normal-test.txt)
- [Adverse test](evidence/adverse-test.txt)
- [Benchmark](evidence/benchmark.txt)
- [Automated tests](evidence/automated-tests.txt)

The earlier parser experiment is in [feasibility-rule-based.txt](../evidence/feasibility-rule-based.txt).

## 7. Implementation status and limits

| Part | Status |
| --- | --- |
| Rule-based event matching | Built; six configured events and the Superstorm Sandy alias |
| Source adapters and aggregation | Built as Python functions; source-labeled fixture results and duplicate filtering |
| Timeout behavior | Built and observed for the selected delayed-FEMA case |
| Python standard library | Reused |
| Three archive sources | Simulated with local JSON files |
| Browser interface and live archive integration | Incomplete; not part of the measured CLI path |
| GitHub CI | Passed after correcting the working directory; see DESIGN.md for the run history |

Known gaps: the current unknown-hurricane detection expression has an escaping error; some unknown events receive the generic unsupported-input response.

Missing or malformed fixture files can raise an exception rather than returning an unavailable-source status.

The wait timeout is applied when each future is collected rather than enforcing a strict deadline from task submission, and a delayed worker may continue briefly after the response returns.

Request IDs use millisecond timestamps and have not been verified to be unique during concurrent requests.

Full C1 fault-injection, zero-match and all-source-failure checks remain to be completed.

The normal and delayed-FEMA evidence does not establish those behaviors.

## 8. Troubleshooting

- If Python cannot find `disaster_search.py`, open the folder containing that file and run `Get-ChildItem` to check the filename.
- If a fixture is missing, run `Get-ChildItem .\data`, restore the missing JSON file, and retry. Do not interpret an exception as zero matches.
- If `python` is not recognized on Windows, try `py --version` and use `py` in place of `python` in the commands above.
- If a simulated timeout occurs, repeat the command without the delay flags to restore the normal test condition.

See [DESIGN.md](../DESIGN.md) for the architecture, requirements, design decisions, test evidence and remaining work.
