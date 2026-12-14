
# Plain-Language Disaster Archive Search Design

**Author:** Raed Jaber  
**Course:** CSC 59866 — Senior Project I  
**Project:** A08 — Discovery Across Independent Research Data Repositories  
**Research foundation:** NSF Project 10, Award 2609535  
**Checkpoint:** Assignment 6 — Final Semester I Design  
**Revision date:** December 14, 2026

## Progress note

For Assignment 6, I revised the search prototype to handle missing and malformed sources, distinguish zero matches from complete source failure, and reject invalid or duplicate records. I replaced the per-future wait with a shared deadline and changed request identifiers to UUIDs. I expanded the automated suite from two to ten tests, covering input boundaries, source failures, recovery, attribution and overlapping requests. GitHub Actions passed all ten tests on the updated commit. An AI-assisted Linux verification reproduced the normal and adverse searches and measured forty correct benchmark outcomes using the unchanged fixture corpus. I reconciled the final design and added maintenance procedures, change analysis, and dependent Semester II milestones. Real archive integration, researcher validation and browser performance remain unverified; these are priorities for the next semester.

## Contents

- [1 Problem research and scope](#1-problem-research-and-scope)
- [2 Requirements and system specification](#2-requirements-and-system-specification)
- [3 Alternatives and selected solution](#3-alternatives-and-selected-solution)
- [4 Architectural design](#4-architectural-design)
- [5 Component design and interfaces](#5-component-design-and-interfaces)
- [6 Data structure design](#6-data-structure-design)
- [7 Algorithm design and execution](#7-algorithm-design-and-execution)
- [8 Failures and security](#8-failures-and-security)
- [9 Implementation and feasibility](#9-implementation-and-feasibility)
- [10 Testing and verification](#10-testing-and-verification)
- [11 Operation, maintenance, and future work](#11-operation-maintenance-and-future-work)
- [12 Revision history, feedback response, and references](#12-revision-history-feedback-response-and-references)

**Status vocabulary:** Implemented means present in the tested code; observed means exercised by recorded evidence; proposed means a design target, not an observation; deferred means intentionally postponed; blocked means a necessary input, validation, or external contract has not been established. These labels apply to the bounded prototype, not to the full NSF system.

---

## 1 Problem research and scope

The primary user is a disaster researcher who needs to discover information about a disaster across independent archives. NSF Award 2609535 motivates broader disaster research and intelligence infrastructure; this individual project implements one smaller discovery capability, not the NSF system itself. W3C DCAT provides a relevant vocabulary for catalog and dataset discovery; the prototype does not claim DCAT compliance.

**Assumed current workflow:** A researcher investigating Hurricane Sandy's New York impacts identifies relevant repositories, searches each separately, checks titles, dates and source provenance, then combines the findings. This creates repeated searching and risks overlooking sources. The workflow is a concrete design scenario, not a verified interview or observation. Direct researcher validation remains blocked by the absence of documented user evidence.

| Stakeholder | Need | Design response |
| --- | --- | --- |
| Disaster researcher | Search one event across repositories | One question and combined source-labeled results |
| Emergency manager or policy stakeholder | Understand completeness and evidence limits | Per-source status, partial flag and explicit no-match distinction |
| Archive owner | Preserve original record identity | Composite source/record key, title, URL and date |

**Semester I contribution (implemented and observed):** A researcher enters one supported event-focused English question, such as `What information is available about Hurricane Sandy?`. The CLI interprets the event, searches three independent synthetic JSON fixtures, and returns validated records with source labels. It also returns useful partial results after a simulated source timeout. The useful result fields are title, source/archive, source-specific record ID, URL and date when available. The synthetic URLs and dates are illustrative, not verified historical metadata.

![A researcher asks a question through one search tool, which searches separate repositories and combines source-labeled results.](assets/workflow.png)

**Figure 1.** Original conceptual discovery workflow. In Semester I the sources are synthetic local fixtures; the browser and real archive connections are Semester II proposals.

**Scope limits:** Six configured disaster events, one explicit alias, English event-name matching, three local files, no accounts or private data. No arbitrary question answering, national-scale infrastructure, prediction, autonomous agents, production security or availability guarantee. The Semester II goal is to add a real adapter and a usable browser interface after validating access and provenance, not to promise comprehensive archive coverage.

---

## 2 Requirements and system specification

| ID | Requirement | Final status and acceptance evidence |
| --- | --- | --- |
| F1 | Identify a single configured event in a supported English question. Reject empty, unsupported and multiple recognized-event inputs. | Implemented; observed T1, T4, T5. Unknown hurricane detection is a limited heuristic. |
| F2 | Submit searches to all configured sources; search the responding sources for records matching the canonical event. | Implemented; observed T1, T3, T5. Live adapters deferred. |
| F3 | Combine validated matches, preserve their originating source, and expose title, record ID, URL and date. | Implemented; observed T1, T2, T3 and T5. |
| F4 | Preserve other source results after a source fails, explicitly identify unavailable sources and warn of incomplete coverage. | Implemented; observed T3, T6, T7, T8, T9. |
| C1 | Never misattribute a returned record or present an unavailable source as a successfully searched zero-match source. Deduplicate only identical source/record keys. | Implemented; observed T1–T3 and T6–T9. Authentic live provenance remains deferred. |
| Q1 | At least 19 of 20 fixed supported queries should return correct results or the defined no-match outcome within 2 seconds when all configured sources are available. | Numerical target observed 20/20 for local `search_event` only (T5); the original user-visible end-to-end target remains proposed pending a browser and real network measurement. |

The configured events are Hurricane Sandy, Hurricane Katrina, Hurricane Harvey, Hurricane Ian, Camp Fire and Northridge earthquake. `Superstorm Sandy` is an alias for Hurricane Sandy. Matching is case-insensitive, normalizes whitespace and respects word boundaries. Bare `Sandy` or `Katrina` are not supported aliases. No arbitrary language understanding is claimed; a sentence with one recognized event and another unrecognized event may be accepted as the recognized event. General multi-event detection is deferred.

**Normal Sandy acceptance:** NOAA N001–N004, FEMA F001–F003, NHC H001–H003; 10 unique records, all available, `partial=false`.

**Adverse acceptance:** with FEMA delayed by 700 ms, return the seven NOAA/NHC records, FEMA unavailable with null count, `partial=true`.

A clean zero-match outcome is different from any unavailable-source outcome.

---

## 3 Alternatives and selected solution

| Alternative | Benefits | Limits and decision |
| --- | --- | --- |
| Rule-based event extraction | Simple, inspectable, no trained model | Selected for the bounded event list. Earlier parser-only test observed 12/12 supported and 3/3 unsupported questions. |
| spaCy entity extraction | Could recognize more varied language | Deferred; adds model dependency, still needs disaster-specific mapping. No equivalent spaCy benchmark was performed. |
| Separate source adapter calls | Exposes independent availability and provenance | Selected; implemented as a shared fixture adapter parameterized by source. |
| One harvested central catalog | Could reduce lookup latency and enable offline searching | Deferred; introduces synchronization, caching, ownership and stale-data risks. |

**Decision D1 — rule-based parser:** F1 does not require open-ended language understanding. Use normalized text and bounded aliases, then reconsider if a validated researcher workload cannot be supported. The trade-off is limited wording, not an assertion that rules outperform NLP generally.

**Decision D2 — independent source access:** F2–F4 and C1 require source-specific behavior. Concurrent calls preserve availability and source identity without creating a permanent central copy. Real adapters must normalize their individual schemas and respect their access policies.

**Decision D3 — one source-search deadline:** Design 5 waited separately when collecting futures, permitting cumulative delays. Design 6 uses a monotonic shared 500 ms deadline and checks completion timestamps, excluding results that finish late. This improves bounded response collection but cannot forcibly stop already-running threads. It is not a hard real-time or whole-process guarantee.

---

## 4 Architectural design

```mermaid
flowchart LR
    U[Researcher] -->|Question and options| CLI[CLI main]
    CLI --> H[search_event]
    H --> P[identify_event]
    P -->|Canonical event| H
    H --> C[Thread pool and shared deadline]
    C --> A[NOAA fixture adapter]
    C --> B[FEMA fixture adapter]
    C --> D[NHC fixture adapter]
    A --> X[(NOAA JSON)]
    B --> Y[(FEMA JSON)]
    D --> Z[(NHC JSON)]
    A -->|Validated source result| G[Combine and determine status]
    B -->|Validated source result or timeout| G
    D -->|Validated source result| G
    G -->|Response dictionary| CLI
    CLI -->|Text or JSON| U
```

**Figure 2.** Implemented logical components within one Python process. The three adapter boxes are separate calls to the same `search_source` function using distinct configuration entries, not deployed services. `search_event` performs coordination and aggregation. Source workers validate and deduplicate records before returning them. The diagram shows timeout status logically produced by the coordinator, not by the JSON file.

| Component | Responsibility | Location and state |
| --- | --- | --- |
| CLI and renderer | Parse flags, display title, ID, date, URL and completeness warning | `main`, `print_human_readable`; temporary |
| Handler/interpreter | Validate query and assign request UUID; resolve event or input error | `search_event`, `identify_event`; temporary |
| Coordinator | Submit concurrent source tasks; exclude late completions | `ThreadPoolExecutor`, `timed_search`; per request |
| Adapter and validator | Load fixed JSON file, validate fields/source, filter and deduplicate | `load_records`, `valid_record`, `search_source` |
| Aggregator | Combine valid matches; compute counts, status and notices | Within `search_event`; per request |
| Configuration and data | Supported event names/aliases, source paths, 0.5 s deadline, synthetic records | Code and JSON; persistent, read-only in normal use |

A browser client, web endpoint, real source-specific connectors, user accounts and caching are deferred. The CLI response dictionary is the starting contract for a future endpoint.

---

## 5 Component design and interfaces

**Critical operation:** `search_event(query, slow_source=None, delay_ms=700) -> dict`. It accepts a string query; the optional delay parameters are controlled demonstration inputs, not a real archive outage. The CLI validates that the selected source is configured and delay is nonnegative. The direct Python function does not fully validate optional delay arguments. The handler generates a UUID request identifier. Input errors return a reduced dictionary with request ID, status and message; valid interpretations return a full response, even on source failure. CLI text and `--json` expose these outcomes. CLI exit code is not a domain-status contract; a caller should inspect `status`.

| Condition | Implemented response | Evidence |
| --- | --- | --- |
| Empty/non-string query | `invalid_input` | T4 empty string; non-string guard implemented |
| No recognized event | `unsupported_input` | T4 |
| Unrecognized hurricane name | `unsupported_event` when the heuristic applies | T4 Maria and Sandyville |
| More than one recognized event | `ambiguous_input` | T4 Sandy and Katrina |
| Valid event and clean matching results | `ok`, `partial=false` | T1 |
| One or more sources fail but some respond | `ok`, `partial=true`, message naming unavailable sources | T3, T6, T7, T9 |
| All sources fail | `search_unavailable`, `partial=true`, empty results | T8 |
| All available, no records, no rejected records | `no_results`, `partial=false` | T8 |
| Invalid records rejected | `partial=true`, rejection count and warning; `ok` unless all unavailable | T2 |

`search_source(source_id, event_name, simulated_delay_ms=0)` returns a source result dictionary. `timed_search` pairs that result with a monotonic finish timestamp. `load_records` uses a fixed source-file path and expects a JSON array. Missing, unreadable and malformed files become unavailable statuses for expected I/O or value errors. Unexpected worker/programming errors are not fully caught; future handling is required. The source status `available` means the source file could be read and evaluated, not that every record was valid.

---

## 6 Data structure design

Four logical records are retained from Design 4, represented by Python values and dictionaries rather than classes.

| Record | Fields and allowed values | Lifetime |
| --- | --- | --- |
| SearchRequest (logical) | `query` string; generated `request_id` string (`REQ-` plus UUID) | Per call; not a separate implemented class |
| DisasterRecord | Nonblank string `record_id`, `event_name`, `title`, `source_id`, `url` (HTTP(S) prefix); `date` string or null | Read from fixture, copied to validated response |
| SourceResult | `source_id`, `status` available/unavailable, `match_count` integer or null, `records` list, `error_message` string/null, `rejected_records` and `duplicate_records` integers | Per source per request |
| SearchResponse | `request_id`, `status`, `event_name`, `results`, `source_results`, `partial`, `rejected_records`, `duplicate_records`, `message` string/null; input errors omit event/results fields | Per request |

**Invariants and ownership:** Each source validates its own records before filtering by exact canonical event. The uniqueness key is `(source_id, record_id)`; repeated keys within one source are retained once, but NOAA:N001 and FEMA:N001 are distinct. The source's `match_count` equals its validated, deduplicated matches; unavailable has `null`, no records, and an error message. A clean available zero-match source has `0` and `[]`. The combined list is the concatenation of validated lists from configured sources. `partial` is true when a source is unavailable or invalid records were rejected. Duplicates alone do not set partial. Malformed records from other events also count as rejected because validation precedes event filtering; this is a conservative source-integrity warning, not event-specific coverage measurement. URLs are syntactically screened by prefix only, not verified as trustworthy destinations; dates are strings, not fully parsed. Record conflicts with the same key keep the first valid match; richer version resolution is deferred.

Fixture data/configuration are persistent, locally authored and synthetic. Real records would retain their original archive's ownership and attribution. Requests and responses are not saved by the program, and no search history is persisted. Evidence files are produced by explicitly running commands, not by the application. No real archive freshness or metadata collection date has been established.

---

## 7 Algorithm design and execution

### 7.1 Critical algorithm (implemented)

```text
search_event(query, optional_delay):
    request_id = new UUID
    if query invalid: return invalid_input
    normalize and match configured names and aliases
    if not exactly one recognized event: return appropriate input status
    event = canonical event
    create thread pool with one worker per configured source
    deadline = monotonic_clock() + 0.5 seconds
    submit each source search concurrently
    wait for completion until deadline
    for each configured source:
        if unfinished or completion timestamp > deadline:
            add unavailable result with null count and timeout reason
        else:
            add returned source result
    shut down executor without waiting for running workers
    concatenate validated records from source results
    total rejected and duplicate counts
    partial = any source unavailable OR any rejected records
    if all sources unavailable: status = search_unavailable
    else if no records AND not partial: status = no_results
    else: status = ok
    return response with source statuses, counts and notices

search_source(source_id, event, delay):
    apply artificial delay if configured
    try reading source-specific JSON array
    on expected read/parse failure: return unavailable
    validate each record's required fields and source ID
    count and reject invalid records
    filter valid records by canonical event
    deduplicate matching records by (source_id, record_id)
    return available with validated match count and diagnostics
```

### 7.2 Normal and interrupted sequences

```mermaid
sequenceDiagram
    actor R as Researcher
    participant CLI
    participant H as Handler and coordinator
    participant N as NOAA
    participant F as FEMA
    participant C as NHC
    R->>CLI: Ask about Hurricane Sandy
    CLI->>H: search_event(query, delay)
    Note over H: Interpret Sandy; start shared 500 ms deadline
    par concurrent fixture calls
        H->>N: Search event
        N-->>H: 4 validated records
    and
        H->>F: Search event
        alt Normal
            F-->>H: 3 validated records
        else Simulated 700 ms delay
            Note over H,F: deadline expires; mark FEMA unavailable
        end
    and
        H->>C: Search event
        C-->>H: 3 validated records
    end
    alt Normal
        H-->>CLI: 10 records, partial=false
    else Interrupted
        H-->>CLI: 7 records, partial=true, FEMA unavailable
    end
    CLI-->>R: Display results, provenance and status
```

**Figure 3.** A single Sandy request uses the same pipeline in both conditions. A late worker is not allowed to modify the returned response; it may nevertheless finish later. The adverse caller can retry without the artificial delay. No fixture data changes. Each call owns its lists and futures; eight simultaneous requests produced distinct UUIDs in T10, not proof of unlimited concurrency or collision impossibility.

---

## 8 Failures and security

| Fault or misuse | Result and recovery | Status |
| --- | --- | --- |
| FEMA delayed beyond deadline | 7 records; FEMA unavailable/null count; retry without delay | Observed T3 |
| Multiple delayed sources | Both excluded by shared deadline; NHC matches retained | Observed T9; no wall-clock bound assertion in that test |
| Missing or malformed file | Mark affected source unavailable; restore valid file and retry | Observed T6/T7 |
| All files missing | `search_unavailable`; restore files | Observed T8 |
| Clean source files with no matches | `no_results`, counts zero, not partial | Observed T8 |
| Misattributed or malformed record | Reject, increment count, mark partial; correct record or adapter | Observed T2 |
| Same record repeated | Keep first valid matching record; count duplicate | Observed T2 |
| Empty, ambiguous or unsupported question | Return input status before source search; revise question | Observed T4 |

Protected assets are source attribution, completeness status and fixture integrity. Source paths come from configuration rather than the query. Expected file errors are reported by class without exposing local file paths. Inputs are not executed as code. The prototype uses public-style synthetic data, no secrets, no authentication and no persistent user history. Untrusted live content is not yet safe to display as HTML; future browser code must escape content and validate outbound links. Further limitations: unexpected worker exceptions can escape, the whole CLI process can wait for running threads at shutdown, resource limits are not established, URLs/dates are only lightly validated, and the parser cannot reliably classify arbitrary unknown events. Proposed remedies are in Section 11; these are not production security guarantees.

---

## 9 Implementation and feasibility

The working path is built with Python standard libraries only (`argparse`, `json`, `pathlib`, `re`, `uuid`, `time`, `concurrent.futures`, `unittest`). Three controlled JSON files simulate independent sources. No external libraries, APIs, database or browser are required.

| Canonical event | NOAA | FEMA | NHC |
| --- | --- | --- | --- |
| Hurricane Sandy | N001–N004 | F001–F003 | H001–H003 |
| Hurricane Katrina | N005–N006 | F004–F005 | H004–H005 |
| Hurricane Harvey | N007 | F006–F007 | H006 |
| Hurricane Ian | N008 | F008 | H007 |
| Camp Fire | N009 | F009 | H008–H009 |
| Northridge earthquake | N010 | F010 | H010 |

The corpus is 30 synthetic records, ten per source. The previously illustrative Sandy FEMA count of two was replaced by three when the fixed corpus was defined before Design 5 testing. The exact corpus and benchmark remain unchanged for Design 6. All six supported events have matches in the ordinary fixtures. Empty temporary fixture arrays are used for a zero-match test. `example.org` URLs and dates must not be cited as real research.

**Earlier feasibility:** Design 3 observed 12/12 supported and 3/3 unsupported parser cases. That test did not measure full search or compare spaCy. [Feasibility script](feasibility_rule_based.py) and [saved output](evidence/feasibility-rule-based.txt).

**Build status:** CLI, rule interpreter, thread coordination, file adapters, validation, aggregation, status distinctions and expanded tests implemented; observed behavior is recorded in Section 10. Real source contracts, researcher workflow validation, browser UI, production scalability and actual freshness are deferred or blocked. No claim of live integration is made.

**Run:** From `Raed/A08_Assignment1_DESIGN_package/design 5 codes`, with Python 3.10+ and all three fixture files (observed on 3.13.5 and 3.14.10):

```bash
python disaster_search.py "What information is available about Hurricane Sandy?"
python disaster_search.py "What information is available about Hurricane Sandy?" --slow-source FEMA --delay-ms 700
python -m unittest -v test_disaster_search
python benchmark_search.py
```

[README](design%205%20codes/README.md) · [Implementation](design%205%20codes/disaster_search.py) · [Tests](design%205%20codes/test_disaster_search.py) · [Benchmark](design%205%20codes/benchmark_search.py).

**Continuous integration:** The [existing workflow](../../.github/workflows/raed-design5-ci.yml) at repository root retains its Design 5 name and runs the current test module in the exact nested working directory. Design 5 initially failed with `ModuleNotFoundError` because the parent folder was used; correcting it produced a passing run. [Failed Design 5 run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/47896109714). Design 6 [actual successful run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/49383874868) executed all ten tests on Ubuntu 26.04.1 / CPython 3.14.10 in 1.380 s. The workflow tests the CLI and boundaries, not the benchmark. Its action-version deprecation warning is recorded; updating actions is a maintenance task, not a claimed fix. [CI excerpt](design%205%20codes/evidence/design6/github-ci.txt).

---

## 10 Testing and verification

### 10.1 Revision and setup

Tested GitHub commit: [`ba11d2db631bd3434aeb947c5e7ec1029c93950c`](https://github.com/huee2001/Senior-Project-I-Peer-Group/commit/ba11d2db631bd3434aeb947c5e7ec1029c93950c). The AI-assisted Linux verification on December 14 used Python 3.13.5, Linux 6.18.64 and 5 logical CPUs, not the student's Windows PC. All six input files (implementation, tests, benchmark, three fixtures) matched the Git blob SHAs at this commit. [Revision manifest and commands](design%205%20codes/evidence/design6/revision.txt). The document-only submission may have a different commit; rerun if code or fixtures change. The student also reported ten tests passed; the independent raw run and actual CI logs are the recorded reproducible evidence.

### 10.2 Normal and adverse operation

| Check | T1 expected | T1 observed | T3 expected | T3 observed |
| --- | --- | --- | --- | --- |
| Event | Sandy | Sandy | Sandy | Sandy |
| NOAA | 4, N001–N004 | 4 correct | 4 | 4 correct |
| FEMA | 3, F001–F003 | 3 correct | Unavailable/null | Unavailable/null verified by JSON test |
| NHC | 3, H001–H003 | 3 correct | 3 | 3 correct |
| Total | 10 | 10 | 7 | 7 |
| Partial | false | false | true | true |
| Search elapsed | Measure | 3.73 ms | Measure | 502.39 ms |

[Raw normal output](design%205%20codes/evidence/design6/normal-test.txt) · [Raw adverse output](design%205%20codes/evidence/design6/adverse-test.txt).

The adverse output names FEMA and provides the other records. Both CLI tests inspect JSON, assert exact expected keys, source statuses and unchanged fixture SHA-256 hashes. Reachable-source coverage is 10/10 normal and 7/7 adverse; complete-fixture coverage is 10/10 (100%) and 7/10 (70%) respectively. These denominators are known only for the controlled corpus. No completeness/freshness claim is made for live archives.

### 10.3 Expanded automated suite and traceability

The ten test methods are grouped below by design test ID; T5 is the separate benchmark, and T8 includes two methods. Temporary copies are used for destructive fault injection. [Raw local tests](design%205%20codes/evidence/design6/automated-tests.txt) report 10/10 in 3.354 s; [CI](design%205%20codes/evidence/design6/github-ci.txt) independently reports 10/10.

| ID / requirement | Test method | Expected and observed |
| --- | --- | --- |
| T1 F1–F3, C1 | `test_normal_search` | 10 exact matches, all available; passed |
| T2 F3, C1 | `test_attribution_and_duplicates` | 2 rejected, 1 duplicate, 10 valid unique composite keys, consistent nested count and partial flag; passed |
| T3 F4, C1 | `test_fema_timeout` | 7 exact matches, FEMA unavailable/null; passed |
| T4 F1 | `test_input_boundaries` | Empty, generic unsupported, Maria, two known events, Sandyville, alias; expected statuses/event observed |
| T6 F4, C1 | `test_missing_source_and_recovery` | 7 then 10 after restoration; passed |
| T7 F4, C1 | `test_malformed_source` | Invalid JSON and non-array become unavailable; passed |
| T8 F4, C1 | `test_all_sources_unavailable`, `test_available_zero_matches` | All missing vs all empty distinguished; both passed |
| T9 F4 | `test_shared_deadline` | Two delayed sources excluded, 3 NHC records; passed |
| T10 isolation | `test_concurrent_request_ids` | 8 unique UUIDs, 10 matches per request; passed |

T2 fixes the prior raw nested count inconsistency. T4 resolves the known-hurricane regex defect but not all language ambiguity. T9 observes exclusion of two delayed sources, not a measured hard wall-clock limit. T10 does not establish production load capacity. Further tests must address unexpected worker exceptions, large workloads, real metadata, cancellation/resource bounds and browser latency.

### 10.4 T5 benchmark and operational baseline

Same 20 fixed supported questions in each condition, all six events (five Sandy, three for each other event), identical 30-record corpus and code. Baseline: all available, no artificial delay. Comparison: FEMA delayed by 700 ms, 500 ms shared deadline. Timing: `perf_counter` immediately before `search_event` until response returned, in milliseconds. Checks compare exact expected record keys, event, source counts/statuses and partial flag. No separate warmup; baseline always first.

| Measurement | Normal baseline | Delayed FEMA |
| --- | ---: | ---: |
| Completed | 20/20 | 20/20 |
| Correct | 20/20 | 20/20 |
| Unsuccessful outcomes | 0 | 0 |
| Correct within 2,000 ms | 20/20 | 20/20 |
| Minimum (ms) | 0.64 | 500.42 |
| Maximum (ms) | 2.62 | 506.01 |
| Mean (ms) | 1.04 | 501.33 |
| Median (ms) | 0.91 | 500.71 |

Measured mean difference: 500.30 ms (from unrounded values). The local Q1 numerical threshold was met, 20/20 vs required 19/20. Adverse correctness means correct partial outcomes, not full coverage. The delay demonstrates the cost of waiting near the deadline; it is not a parser comparison. Excludes CLI startup, rendering, worker completion after return and external network access. Single small fixed workload, fixed condition order and one environment limit conclusions. No speedup claim versus Design 5: its Windows/Python 3.14.7 means were 4.47 and 513.66 ms on different hardware/software.

[New raw benchmark](design%205%20codes/evidence/design6/benchmark.txt) · [Original Design 5 benchmark](design%205%20codes/evidence/benchmark.txt). Preserve both.

### 10.5 Requirement-to-evidence and remaining work

F1 maps to D1, interpreter and T1/T4/T5; F2 to D2, coordinator and T1/T3/T5; F3/C1 to the validation and composite-key rules, T1/T2/T3/T5; F4 to D2/D3 and T3/T6–T9; Q1 to T5's normal baseline.

The supported local behavior is observed. General language understanding, actual archive provenance, external outage handling, user-visible Q1 and production reliability are not established. Section 11 provides concrete completion criteria.

Historical local evidence remains available: [normal](design%205%20codes/evidence/normal-test.txt), [adverse](design%205%20codes/evidence/adverse-test.txt), [tests](design%205%20codes/evidence/automated-tests.txt).

---

## 11 Operation, maintenance, and future work

### 11.1 Startup, diagnosis and recovery

1. Open the directory named `design 5 codes`, check `python --version`, verify the three JSON files exist, and run the normal command in Section 9. No credentials or installation beyond Python are needed. Run the automated suite before changing source or fixture files.
2. If the output is unexpected, use `--json` to inspect request UUID, event, status, source status/counts, error message, rejected/duplicate counts and partial flag. Check that a source count is null when unavailable, not zero. For CI module errors, verify the root workflow and its nested working directory. For slow responses, compare against the same environment and corpus, not the old Windows timing.
3. Retry simulated timeouts without flags. For missing or malformed data, restore the fixture from the tested revision, verify SHA-256 against the manifest, then rerun normal/adverse tests. For invalid attribution, correct the source mapping, do not relabel unverified records, and rerun T2. For input errors, use a supported event or alias. If an unexpected exception escapes, record the failing input and trace in a development log without publishing secrets; restore known-good code and run regression tests. Late workers cannot be forcibly stopped, so avoid unbounded overlapping requests until cancellation/resource limits are added.

[Run instructions](design%205%20codes/README.md) and [revision manifest](design%205%20codes/evidence/design6/revision.txt).

### 11.2 Likely future change — integrate one real archive

**Proposed:** Investigate a documented public NOAA archive as the first candidate; access, stable event identifiers, terms, rate limits and metadata are not yet verified. Do not claim an available API contract. If the candidate fails feasibility, document why and select another public archive before implementation.

| Affected area | Change and consequence |
| --- | --- |
| Components | Introduce a dedicated live adapter behind the coordinator; retain fixture adapter for regression. Add bounded HTTP timeouts and cancellation/resource policy. |
| Interfaces | Preserve `SourceResult` and `SearchResponse` concepts; distinguish timeout, rate limit, authorization/access denial and schema error; expose data origin and retrieval time. Make error statuses inspectable by browser callers. |
| Data | Map stable external record and event IDs, title, original URL, event/publication date and retrieved-at timestamp. Clearly label real vs simulated records; leave unknown dates null; do not claim archive completeness from fixture IDs. |
| Algorithm | Translate canonical event into documented source query; handle pagination and rate limits within a bounded budget, validate/normalize results and avoid claiming zero matches on partial page retrieval. |
| Tests | Keep T1–T10 and original fixture benchmark. Add adapter contract tests with saved public sample responses and injected failures; verify source attribution, unknown fields, pagination, rate-limit behavior and stale-data warnings. Add a separately labeled live smoke test and browser timing. |
| Operations | Document credentials if required, never commit secrets, respect usage terms, diagnose external status and preserve local fallback only if labeled as synthetic or stale. |

### 11.3 Semester II continuation plan (proposed)

| Milestone | Dependency | Completion criterion |
| --- | --- | --- |
| M1 Weeks 1–2: validate workflow and first archive contract | Semester I design and public documentation/access | Document one researcher walkthrough or documented equivalent; select one archive with a usable access contract, stable IDs, metadata mapping, terms and sample response. If blocked, record the reason and choose an alternative. |
| M2 Weeks 3–5: real adapter and failure handling | M1 | Return at least one verified public event result with original link and source, record retrieval time, pass mock contract tests for success/empty/timeout/malformed/rate-limit, maintain existing ten regression checks. |
| M3 Weeks 6–8: browser interface and backend endpoint | Stable response contract from M2; UI may be prototyped with fixtures earlier | Enter a supported question, show combined results and per-source status, explicit partial notice, invalid input and retry. Label fixture vs live sources. Complete keyboard-accessible walkthrough. |
| M4 Weeks 9–11: reliability and performance | M2 and M3 | Bound worker/network resource usage, handle unexpected errors, measure 20 fixed user-visible searches plus adverse cases; report 19/20 target result honestly and document environment/limits. |
| M5 Weeks 12–end: evaluation and handoff | M1–M4 | Reproduce from a clean checkout, verify CI, complete provenance/freshness and responsible-design review, conduct documented usability walkthrough if available, deliver final evidence and maintenance instructions. |

The December final demonstration may show a fixture-backed browser concept as proposed Semester II behavior, but it must not be confused with the tested Semester I CLI or a real archive integration. The first concrete action is M1: document a real archive contract and a small verified sample mapping before coding a live adapter.

### 11.4 Risks and responsible design

| Risk | Response |
| --- | --- |
| Real archive access, latency, terms or schema changes | Validate documented contract, isolate adapters, respect rates and licenses, record retrieval time and errors. |
| Incomplete or biased coverage | Show source-level availability and provenance; distinguish no matches, missing data and incomplete coverage; don't represent absence as proof. |
| Incorrect event/record identity | Require stable IDs, validate fields and mapping, expose ambiguity, retain source links and test conflicts. |
| Misleading research or emergency use | Clearly identify prototype/synthetic data and limitations; never present it as an emergency-response or predictive decision service. |
| Privacy and unsafe content | Use public non-sensitive records; no saved query history by default; escape browser content, validate URLs, avoid secrets in logs and public repo. |
| Deadline/resource exhaustion | Add bounded concurrency and HTTP cancellation, separate response and worker completion timing; regression test delayed sources. |
| Accessibility and usability | Use labeled controls, readable source/status text not color alone, keyboard access and researcher feedback. |

---

## 12 Revision history, feedback response, and references

### 12.1 Revision history

| Checkpoint | Substantive work |
| --- | --- |
| Assignment 1, Nov 5 | Narrowed NSF-inspired discovery problem; affected researcher, Sandy scenario, contribution and scope. |
| Assignment 2, Nov 13 | Requirements F1–F4/C1/Q1, acceptance checks, comparison of parser options. |
| Assignment 3, Nov 22 | Rule-based decision, context/architecture, critical operation, 12/12 and 3/3 parser feasibility. |
| Assignment 4, Nov 30 | Logical records, composite key, source statuses, pseudocode, sequences, adverse and misuse cases, test and maintenance plans. |
| Assignment 5, Dec 7 | Working CLI, 30 fixtures, normal/adverse tests, 40-query benchmark, README and CI working-directory correction; documented limitations. |
| Assignment 6, Dec 14 | Fixed deadline, regex, validation, explicit statuses, read errors, UUIDs, URL rendering; expanded tests, matched revision benchmark and actual CI evidence; reconciled all sections and added dependent milestones/change analysis. |

### 12.2 Instructor feedback and design responses

| Prior comment | Resulting change and effect | Status |
| --- | --- | --- |
| A1: support the researcher task/workflow with concrete evidence | Section 1 gives a specific assumed Sandy task and clearly labels lack of real user validation. M1 seeks documented validation. | Partial; real walkthrough not available. |
| A1: define useful result and concrete sources/IDs | Sections 1, 2, 6, 9 define title, source, ID, URL, date, three fixture sources and expected IDs; T1/T3 verify them; URLs now visible in text. | Resolved for fixtures. |
| A1: distinguish no matches from source not searched | Section 5 contract and Section 8 failure cases; Design 6 `no_results`/`search_unavailable`; T8 verifies null vs zero. | Observed resolution. |
| A1: distinguish reachable and complete coverage; collection date/freshness | Section 10 computes Sandy 100% reachable/70% complete during outage; labels illustrative dates, proposes retrieval timestamp in M2. | Partial; no live freshness evidence. |
| A2: exact known events/aliases, two-event/no-event/unknown boundaries | Sections 2 and 5 freeze six names and alias; corrected word boundary and unknown hurricane heuristic; T4 observed. | Resolved for bounded inputs; arbitrary unknown events deferred. |
| A2: fixed workload/corpus and timeout | Sections 3, 7, 9, 10 specify 30 records, 20 queries and shared 500 ms deadline; T3/T9 and T5 recorded. | Observed for fixtures; cancellation/real latency deferred. |
| A2: compare parsers on same concrete cases | Section 3 records rule-based evidence and exact workload; spaCy not benchmarked. | Partial; defer direct NLP comparison until user workload warrants it, not a claim of superiority. |
| Design 5 observed prototype weaknesses | Sections 5–10 reflect implemented fixes and expanded regression suite; Section 11 retains remaining limits. | Observed fixes in test scope. |

No specific additional instructor or peer feedback on my own design after the recorded A1/A2 comments is available in the supplied record. I do not attribute invented comments to a peer. The separate oral review of my selected group mate is not a written design revision. Any later actual feedback should be recorded with the affected section and resulting change, including changes made after submission. No documented comment was deliberately declined; the deferred comparison and live-workflow items have explicit reasons above.

### 12.3 Assistance, attribution and references

AI assistance was used to organize Markdown, draft diagrams, implement and revise the Python prototype and fixtures, create tests and benchmarks, write the run instructions and prepare the evidence package. I ran the earlier Design 5 Windows experiments, uploaded the code and corrected CI's working directory. The new Design 6 Linux evidence was independently executed with AI assistance on byte-matched files; the hosted CI evidence is from the actual GitHub job. The fixture data are synthetic. No real-world archive or researcher validation is claimed.

1. National Science Foundation, [Award 2609535: AI-Driven National Synthesis Hub for Convergent Disaster Research and Intelligence](https://www.nsf.gov/awardsearch/show-award?AWD_ID=2609535).
2. W3C, [Data Catalog Vocabulary (DCAT) Version 3](https://www.w3.org/TR/vocab-dcat-3/).
3. spaCy, [English trained pipelines](https://spacy.io/models/en/) and [linguistic features](https://spacy.io/usage/linguistic-features), considered alternative, not benchmarked.
4. CSC 59866 Fall 2026, Software Project Design Handbook, Design Checkpoints and Design Document Template, supplied course materials.
5. [Tested source revision](https://github.com/huee2001/Senior-Project-I-Peer-Group/commit/ba11d2db631bd3434aeb947c5e7ec1029c93950c) and [hosted CI run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/49383874868).

### 12.4 Evidence index and submission layout

- [Original feasibility script](feasibility_rule_based.py) and [output](evidence/feasibility-rule-based.txt).
- [Design 5 historical benchmark](design%205%20codes/evidence/benchmark.txt).
- [Design 6 normal](design%205%20codes/evidence/design6/normal-test.txt), [adverse](design%205%20codes/evidence/design6/adverse-test.txt), [automated tests](design%205%20codes/evidence/design6/automated-tests.txt), [benchmark](design%205%20codes/evidence/design6/benchmark.txt), [CI](design%205%20codes/evidence/design6/github-ci.txt), [revision](design%205%20codes/evidence/design6/revision.txt).
- [README](design%205%20codes/README.md), [workflow at repository root](../../.github/workflows/raed-design5-ci.yml), [code](design%205%20codes/disaster_search.py), [tests](design%205%20codes/test_disaster_search.py), [benchmark script](design%205%20codes/benchmark_search.py).

**Focused continuation question:** Which public disaster archive can provide a stable event/record mapping, reliable provenance and a documented access/error contract for the first live adapter, without implying complete coverage of a disaster?
