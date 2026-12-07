
# Plain-Language Disaster Archive Search Design

**Author:** Raed Jaber  
**Course:** CSC 59866  
**Project:** A08 — Discovery Across Independent Research Data Repositories  
**Narrowed project:** Plain-Language Search Across Disaster Data Archives  
**Based on:** NSF Project 10, Award 2609535  
**Current assignment:** Assignment 5 — Working Path and Initial Evidence  
**Last updated:** December 7, 2026  

## Progress note

For Assignment 5, I connected the rule-based event interpreter to three local JSON sources and created a working command-line search. I ran a normal Hurricane Sandy search and received all ten expected records. I then delayed FEMA by 700 ms and received seven records from the other two sources, with FEMA correctly marked unavailable. My benchmark returned correct outcomes for all 20 normal and 20 adverse questions. I also ran two automated tests locally and configured GitHub Actions. The first CI run failed because the working directory did not match my repository structure; correcting the path produced a passing run. I added reproducible run instructions and reconciled the design with the implementation. The browser interface, live archive connections, strict timeout handling and additional boundary tests remain unfinished.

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

---

## 1 Problem research and scope

### 1.1 Problem and affected people

The primary user for this project is a **disaster researcher** who needs to find information that may be stored across separate disaster-data archives.

The larger NSF Project 10 discusses a broader system for disaster research and intelligence, but this project takes only one small capability from that idea: a researcher should be able to ask one event-focused question and receive combined, source-labeled results from a few independent sources.

The first prototype focuses on one bounded task rather than attempting to build the full larger system.

### 1.2 Current workflow

**Assumption to verify:** A disaster researcher who needs information from several independent archives may currently have to identify relevant sources, open them separately, search them separately, inspect the different result formats, and combine useful findings manually.

I do not claim that every disaster researcher follows exactly this workflow. This remains an assumption that still needs direct validation through a researcher walkthrough or another documented example.

A simplified assumed workflow is:

1. The researcher identifies a disaster event and information need.
2. The researcher decides which archives may contain useful material.
3. The researcher searches each archive separately.
4. The researcher reviews results from the different sources.
5. The researcher manually connects the relevant information.

### 1.3 Concrete scenario

A disaster researcher wants to know what information is available about **Hurricane Sandy**.

A representative supported question is:

> What information is available about Hurricane Sandy?

The proposed prototype identifies `Hurricane Sandy` as the event, searches two or three configured sources, and combines matching records into one result set.

Every displayed result keeps its source attribution.

The first prototype does not claim to understand arbitrary natural-language questions. The supported input is deliberately limited to event-focused English questions that name one supported disaster event.

The selected adverse case is that one configured source becomes unavailable while the other sources still respond.

### 1.4 Stakeholders and needs

| Stakeholder | Main need | Current concern |
| :--- | :--- | :--- |
| Disaster researcher | Find related disaster information through one search path | Relevant information may exist across separate archives |
| Emergency manager or policy stakeholder | Understand where returned information came from | Results need visible source attribution |
| Data repository or archive owner | Keep records identifiable as coming from the original source | Combined results must not hide or change source identity |

### 1.5 Evidence and assumptions

**Documented problem area:** NSF Project 10 motivates connecting existing disaster archives and supporting easier discovery across them.

**Existing metadata approach:** W3C DCAT Version 3 provides a vocabulary for describing datasets and data services in a common way and is relevant to discovery across catalogs.

**Assumption:** Event-focused questions that name one disaster event are a useful first input type for the prototype.

**Assumption:** Two or three simplified source adapters are enough to demonstrate the core operation during the six-week design period.

### 1.6 Six-week contribution

The six-week contribution is one small end-to-end capability:

> A disaster researcher enters an event-focused question that names one supported disaster event. The prototype identifies the event, searches two or three simplified disaster-data sources, and returns one combined list of matching results with a source label for every result.

The normal case is that all configured sources respond.

The selected adverse case is that one source is unavailable. The proposed behavior is to return results from the available sources and clearly mark the unavailable source.

### 1.7 Semester II scope

Possible later work includes:

- connecting to more realistic public disaster-data sources,
- expanding the supported event set,
- supporting more flexible questions,
- improving result filtering and ranking,
- improving provenance and freshness information,
- and revisiting the language-processing approach if simple event matching becomes too limited.

### 1.8 Exclusions

The current six-week prototype does not attempt to build:

- a national-scale disaster-data platform,
- the full DISCAT 2.0 architecture,
- multiple autonomous AI agents,
- a complete disaster knowledge graph,
- arbitrary natural-language question answering,
- production authentication and authorization,
- private or sensitive disaster-data handling,
- disaster prediction,
- or production-scale reliability guarantees.

### 1.9 Workflow / context image

![A disaster researcher sends an event-focused question to the search prototype. The prototype searches several sources and returns combined source-labeled results.](assets/workflow.png)

**Figure 1.** The project focuses on one search path. A disaster researcher asks an event-focused question, the prototype searches a few independent sources, and the user receives combined results with source labels.

---

## 2 Requirements and system specification

The following requirements describe the proposed behavior of the six-week prototype.

### 2.1 Initial requirements

| ID | Required behavior and conditions | Acceptance check |
| :--- | :--- | :--- |
| **F1** | When the user enters a supported event-focused English question that names one known disaster event, the system identifies the event to search. | Enter `What information is available about Hurricane Sandy?` and verify that the interpreted event is `Hurricane Sandy`. |
| **F2** | After identifying the event, the system searches every configured source that is available for matching records. | Use controlled source data with matching and nonmatching records and verify that each available source is searched. |
| **F3** | The system combines matching records into one result list and shows the originating source for every displayed result. | Search for an event with matches in more than one source and verify the expected records and source labels. |
| **F4** | If one configured source is unavailable, the system still returns results from sources that responded and identifies the unavailable source. | Hold one controlled source unavailable and verify that available results remain visible with an unavailable-source notice. |
| **C1** | Every displayed result must keep the correct source attribution. An unavailable source must not be presented as successfully searched. | Seed each source with identifiable records and compare displayed labels and statuses with the controlled input. |
| **Q1** | **Proposed target:** At least 19 of 20 supported queries should produce a final displayed result or defined no-match outcome within **2 seconds** on the documented local setup when all configured sources are available. | Run 20 fixed supported queries and measure elapsed time from `search_event` submission to final response. |

Q1 remains the intended end-to-end target. Assignment 5 met its numerical target for the local `search_event` measurement (20/20 correct within 2 seconds); browser rendering and real archive access have not been measured. See Section 10.6.

### 2.2 Ordinary example

**Input**

```text
What information is available about Hurricane Sandy?
```

**Interpreted event**

```text
Hurricane Sandy
```

**Illustrative source records**

```text
Source A -> Hurricane Sandy event summary
Source B -> Hurricane Sandy research report
Source C -> Hurricane Katrina response report
```

**Expected output**

```text
Results for Hurricane Sandy

- Hurricane Sandy event summary
  Source: Source A

- Hurricane Sandy research report
  Source: Source B
```

The Hurricane Katrina record must not appear.

### 2.3 Unsuccessful input

```text
What information is available?
```

Expected result:

```text
Please name a supported disaster event to search.
```

### 2.4 Unavailable-source example

```text
NOAA: 4 matches
FEMA: unavailable
NHC: 3 matches

Results are partial.
```

The unavailable source must not be shown as `0 matches`.

### 2.5 Input-boundary rules

| Input type | Expected interpretation |
| :--- | :--- |
| Exact supported event | Identify that event |
| Supported alias, if configured | Map alias to canonical event |
| Two supported events | `ambiguous_input` and ask user to choose one |
| No event name | `unsupported_input` |
| Unknown event | `unsupported_event` |

Implemented alias in Assignment 5:

```text
Superstorm Sandy -> Hurricane Sandy
```

---

**Assignment 5 boundary update:** The six configured canonical event names and the alias `Superstorm Sandy` are listed in Section 9.2. Bare names such as `Sandy` and `Katrina` are not configured aliases. Unknown-hurricane classification is not reliable in this revision; see Sections 5 and 10.

## 3 Alternatives and selected solution

### 3.1 Approach A — Rule-based event-name extraction

The baseline uses a small list of supported disaster events and simple text normalization and matching.

**Strengths:** simple, inspectable, easy to test, low overhead, and appropriate for the bounded input set.

**Limitations:** only recognizes configured events, may fail on misspellings, requires explicit aliases, and does not provide general natural-language understanding.

### 3.2 Approach B — spaCy named-entity processing

The second approach would use spaCy and a trained English pipeline to identify named information in the question.

**Strengths:** more flexible language-processing potential and possible future support for other entities.

**Limitations:** additional trained model, higher complexity, and still may need project-specific rules.

### 3.3 Comparison

| Criterion | Rule-based baseline | spaCy approach |
| :--- | :--- | :--- |
| Supports bounded known-event questions | Yes | Candidate |
| Easy to understand/debug | High | Moderate |
| Additional trained model required | No | Yes |
| Complexity | Low | Higher |
| Future flexibility | Limited | Higher potential |
| Fit for current six-week scope | Strong | Possible, but more complex |
| Current project evidence | 12/12 supported questions passed | No demonstrated improvement yet |

### 3.4 Selected solution

For the six-week prototype, the selected solution is **rule-based event-name extraction**.

Observed Design 3 result:

```text
Supported questions correct: 12/12
Unsupported questions correctly rejected: 3/3
```

This supports the bounded use case, not arbitrary natural language.

### 3.5 Decision record 1 — Event interpretation

**Context:** F1 requires identification of one supported event.

**Options:** rule-based matching or spaCy.

**Choice:** rule-based matching.

**Reasons:** simple, fits scope, and passed the controlled feasibility test.

**Consequences:** limited flexibility.

**Reconsideration:** if realistic supported questions cannot be handled reliably.

### 3.6 Decision record 2 — Source access

**Context:** F2–F4 require searching independent sources and handling partial failure.

**Options:** separate adapters or one central harvested catalog.

**Choice:** separate source adapters.

**Reasons:** directly represents independent repositories and makes unavailable-source behavior visible.

**Consequences:** requires normalization and partial-failure handling.

**Reconsideration:** if real-source latency, limits, or outages make direct searching impractical.

---

## 4 Architectural design

### 4.1 System context

```mermaid
flowchart LR
    U[Disaster Researcher]
    S[Plain-Language Disaster Search Prototype]
    A[NOAA synthetic fixture]
    B[FEMA synthetic fixture]
    C[NHC synthetic fixture]

    U -->|Event-focused question| S
    S -->|Search request| A
    S -->|Search request| B
    S -->|Search request| C
    A -->|Records or unavailable status| S
    B -->|Records or unavailable status| S
    C -->|Records or unavailable status| S
    S -->|Combined results and source status| U
```

**Figure 2.** System context for the bounded search path.

### 4.2 Main running parts

```mermaid
flowchart LR
    UI[CLI main and renderer]
    H[search_event]
    Q[identify_event]
    SC[ThreadPoolExecutor coordinator]
    A[NOAA Adapter]
    B[FEMA Adapter]
    C[NHC Adapter]
    N[Validation and aggregation]
    CFG[(Known Events and Source Configuration)]
    DA[(NOAA Fixture Data)]
    DB[(FEMA Fixture Data)]
    DC[(NHC Fixture Data)]

    UI -->|Question| H
    H --> Q
    Q -->|Read known events| CFG
    Q -->|Event name| SC
    SC --> A
    SC --> B
    SC --> C
    A --> DA
    B --> DB
    C --> DC
    A -->|Records or status| N
    B -->|Records or status| N
    C -->|Records or status| N
    N -->|Combined response| H
    H -->|Results and status| UI
```

**Figure 3.** The Search Handler coordinates interpretation, source searching, and aggregation.

### 4.3 Responsibilities

- **Command-line interface:** `main()` accepts the question and options; `print_human_readable()` or JSON output displays the response. Web UI remains planned.
- **Search Handler:** coordinates one complete request.
- **Query Interpreter:** identifies one supported disaster event.
- **Source Coordinator:** sends the event to each configured adapter.
- **Source Adapter:** the shared `search_source` and `load_records` functions use separate source IDs and files. Dedicated real-source adapters are deferred.
- **Result Normalizer and Aggregator:** validates, normalizes, deduplicates, combines, and records source status.

### 4.4 Saved state

Persistent prototype data may include supported events, aliases, source configuration, fixture records, and test data.

Temporary state includes request ID, interpreted event, source results, combined records, and partial status.

### 4.5 Where parts run

All current components run in one Python process on the development computer. A thread pool submits three source searches; there is no network service or browser interface.

### 4.6 Build, reuse, and simulate

**Built:** CLI, query interpreter, handler, coordinator, shared fixture adapter, source-label validation, aggregation, and selected timeout behavior. Full normalization/schema validation and browser UI are deferred.

**Reuse:** Python, standard libraries, JSON.

**Simulate:** first source integrations with controlled fixture data.

---

## 5 Component design and interfaces

### 5.1 Component responsibility table

| Component | Responsibility | Input | Output |
| :--- | :--- | :--- | :--- |
| Command-line interface | Accept question and display outcome | CLI arguments | Text or JSON response |
| Search Handler | Coordinate search | Query string and optional delay arguments | Response dictionary |
| Query Interpreter | Identify supported event | Query + config | Canonical event or input error |
| Source Coordinator | Search all configured sources | Event | `SourceResult` values |
| Source Adapter | Search one source | Event | `SourceResult` |
| Result Normalizer and Aggregator | Validate and combine | Source results | Combined records and status |
| Configuration | Store event/source/timeout settings | Config data | Read-only config |

### 5.2 Critical operation — `search_event`

**Linked requirements:** F1, F2, F3, F4, C1.

Implemented function: `search_event(query, slow_source=None, delay_ms=700)`. The handler generates a millisecond timestamp request ID internally. The planned `SearchRequest` object is not a separate implemented type. A successful interpretation returns a dictionary with `status`, `request_id`, `event_name`, `results`, `source_results`, `partial`, `rejected_records`, and `message`. Input errors return only `request_id`, `status`, and `message`.

| Condition | Intended result | Assignment 5 implementation |
| --- | --- | --- |
| Empty question | `invalid_input` | Implemented; boundary test pending |
| No supported event | `unsupported_input` | Implemented; full path boundary test pending |
| Unknown event | `unsupported_event` | Regex escaping defect; may return `unsupported_input` |
| Two supported event names | `ambiguous_input` | Implemented; boundary test pending |
| Valid event, no records | `no_results` | No distinct status yet; currently `ok` with empty results if all respond |
| One source delayed | Partial response | Implemented and observed |
| All sources unavailable | `search_unavailable` | Not implemented as distinct status; CLI can inject only one delayed source |
| Missing or invalid fixture | Unavailable source without losing other results | Not implemented; exception can escape |

The timeout is a 0.5-second wait applied when collecting each future, not a strict deadline measured from submission. The CLI text output shows titles, source/record IDs and dates; `--json` includes the placeholder URLs. The future browser interface should expose all useful result fields.

---

## 6 Data structure design

The design uses four logical record types. The current code uses strings and Python dictionaries rather than separate classes:

1. `SearchRequest`
2. `DisasterRecord`
3. `SourceResult`
4. `SearchResponse`

### 6.1 SearchRequest

| Field | Type | Required | Example |
| :--- | :--- | :--- | :--- |
| `request_id` | string | Yes | `REQ-001` |
| `query` | string | Yes | `What information is available about Hurricane Sandy?` |

### 6.2 DisasterRecord

| Field | Type | Required | Example |
| :--- | :--- | :--- | :--- |
| `record_id` | string | Yes | `001` |
| `event_name` | string | Yes | `Hurricane Sandy` |
| `title` | string | Yes | `Hurricane Sandy Event Summary` |
| `source_id` | string | Yes | `NOAA` |
| `url` | string | Yes for fixture design | `https://example.org/sandy-001` |
| `date` | string or null | No | `2012-10-29` |

A useful controlled-prototype result includes title, source/archive, URL, and date when available.

### 6.3 Uniqueness

The unique record key is:

```text
source_id + record_id
```

So:

```text
NOAA:001
FEMA:001
```

are different records.

### 6.4 SourceResult

| Field | Type | Required | Example |
| :--- | :--- | :--- | :--- |
| `source_id` | string | Yes | `NOAA` |
| `status` | string | Yes | `available` |
| `match_count` | integer or null | Yes | `4` |
| `records` | list | Yes | `[ ... ]` |
| `error_message` | string or null | No | `Source timed out` |

Zero matches:

```json
{
  "source_id": "FEMA",
  "status": "available",
  "match_count": 0,
  "records": [],
  "error_message": null
}
```

Unavailable:

```json
{
  "source_id": "FEMA",
  "status": "unavailable",
  "match_count": null,
  "records": [],
  "error_message": "Source timed out"
}
```

### 6.5 SearchResponse

| Field | Type | Required |
| :--- | :--- | :--- |
| `request_id` | string | Yes |
| `event_name` | string | Yes after successful interpretation |
| `results` | list of `DisasterRecord` | Yes |
| `source_results` | list of `SourceResult` | Yes |
| `partial` | boolean | Yes |
| `message` | string or null | No |

The implemented response also contains `status` (string) and `rejected_records` (integer on successful interpretation). Error responses omit the remaining fields. Timestamp IDs may collide under simultaneous requests; uniqueness is not established.

### 6.6 Relationships

```text
SearchRequest
    |
    v
SearchResponse
    |
    v
SourceResult
    |
    v
DisasterRecord
```

### 6.7 Ownership and persistence

Real archive records would remain owned by their sources. Current records are locally authored synthetic fixtures with simulated source labels, not actual records from those organizations.

The prototype may persist configuration, fixtures, and test data, but does not need to persist user questions or completed responses.

### 6.8 Data rules

1. `request_id` identifies one request.
2. `source_id + record_id` uniquely identifies a record.
3. `event_name` and `title` cannot be empty.
4. Each record must keep the correct `source_id`.
5. If a source is available, `match_count` equals returned matches.
6. Available + no records means `match_count = 0`.
7. Unavailable means `match_count = null`.
8. Unavailable is not zero matches.
9. `partial = true` when at least one source is unavailable.
10. A duplicate `source_id + record_id` appears at most once in the combined result list.

Current limits: the nested `source_results` preserve raw fixture matches and counts before validation/deduplication. Empty title or event fields are not comprehensively validated. These rules are design targets where not yet enforced; fix the nested counts and validate schemas before using untrusted data.

---

## 7 Algorithm design and execution

### 7.1 Main pseudocode (implemented path)

```text
FUNCTION search_event(query, slow_source, delay_ms):
    request_id = timestamp in milliseconds
    IF query is empty: RETURN invalid_input
    interpretation = identify_event(query)
    IF interpretation is not ok: RETURN input error
    event = interpretation.event
    SUBMIT one search_source task per configured source to thread pool
    FOR each future in source configuration order:
        TRY collect result with a 500 ms wait timeout
        ON timeout: append unavailable result with null count
        OTHERWISE append returned result
    shutdown executor without waiting for running tasks
    combined_records = empty list
    seen_keys = empty set
    rejected_records = 0
    FOR each available source result:
        FOR each matching record:
            IF record.source_id differs from source result.source_id:
                increment rejected_records; CONTINUE
            key = source_id + ':' + record_id
            IF key not seen: add record and key
    partial = any source unavailable
    RETURN dictionary with records, source statuses, partial flag and message
```

The event interpreter normalizes case and whitespace, checks configured names and aliases using substring matching, and rejects multiple recognized canonical events. Unknown-event classification needs correction (Section 5.2).

### 7.2 Source search

```text
FUNCTION search_source(source_id, event, simulated_delay_ms):
    IF delay > 0: sleep for configured delay
    READ source-specific JSON file
    SELECT records whose event_name equals event
    RETURN available SourceResult with matches and count
```

The coordinator handles a future timeout, not the adapter. The current wait limit is 500 ms; the benchmark uses a 700 ms artificial delay for FEMA. Workers may continue after a timed-out response returns, but their late results are not appended to that response. A strict per-source deadline and exception handling are future corrections.

### 7.3 Normal sequence

```mermaid
sequenceDiagram
    actor R as Researcher
    participant UI as CLI
    participant H as Search Handler
    participant Q as Query Interpreter
    participant SC as Source Coordinator
    participant A as NOAA Adapter
    participant B as FEMA Adapter
    participant C as NHC Adapter
    participant N as Aggregator

    R->>UI: Hurricane Sandy question
    UI->>H: Query and delay options
    H->>Q: Interpret query
    Q-->>H: Hurricane Sandy
    H->>SC: Search Hurricane Sandy
    SC->>A: Search
    SC->>B: Search
    SC->>C: Search
    A-->>N: Available + records
    B-->>N: Available + records
    C-->>N: Available + records
    N-->>H: Combined records
    H-->>UI: partial=false
    UI-->>R: Complete result
```

### 7.4 Interrupted sequence

```mermaid
sequenceDiagram
    actor R as Researcher
    participant UI as CLI
    participant H as Search Handler
    participant Q as Query Interpreter
    participant SC as Source Coordinator
    participant A as NOAA Adapter
    participant B as FEMA Adapter
    participant C as NHC Adapter
    participant N as Aggregator

    R->>UI: Hurricane Sandy question
    UI->>H: Query and delay options
    H->>Q: Interpret query
    Q-->>H: Hurricane Sandy
    H->>SC: Search Hurricane Sandy
    SC->>A: Search
    SC->>B: Search
    SC->>C: Search
    A-->>N: Available + records
    C-->>N: Available + records
    B--xN: Timeout
    N-->>H: Partial response
    H-->>UI: FEMA unavailable, partial=true
    UI-->>R: Available results + partial notice
```

### 7.5 Overlap and retries

`NOAA:001` and `FEMA:001` are separate because the source is part of the key.

Repeated `NOAA:001` is a duplicate and appears once.

Timed-out sources are not retried indefinitely during the same request. A later request may try them again.

Each call creates its own futures, list and seen-key set; no response history is saved. Request IDs use millisecond timestamps and can collide; overlapping requests have not been tested. A late task is not used to mutate the returned response. A later independent call can retry the source.

### 7.6 Protecting C1

C1 is protected by:

1. adapter-specific source IDs,
2. `record.source_id == source_result.source_id` validation,
3. unique key `source_id + record_id`,
4. rejecting inconsistent records rather than silently relabeling them.

---

## 8 Failures and security

### 8.1 One source times out

Example:

```text
NOAA: 4 matches
FEMA: unavailable
NHC: 3 matches

Results are partial.
```

The current request finishes using the available results.

### 8.2 All sources unavailable

Caller sees:

```text
Search unavailable.
None of the configured sources could be searched.
Please try again later.
```

The intended system must not claim zero results. This distinct all-unavailable outcome is still unimplemented and untested.

### 8.3 Wrong source attribution

If:

```text
SourceResult.source_id = NOAA
record.source_id = FEMA
```

the inconsistent record is rejected.

### 8.4 Duplicate record

Repeated:

```text
NOAA:001
NOAA:001
```

appears once.

### 8.5 Misuse case — empty/unsupported input

The system stops before searching sources and asks for a supported event.

### 8.6 Misuse case — multiple events

Example:

```text
Show me information about Hurricane Sandy and Hurricane Katrina.
```

Expected:

```text
ambiguous_input:
Please select one disaster event to search.
```

### 8.7 Selected adverse demonstration

In Assignment 5, FEMA was intentionally delayed by 700 ms beyond the configured 500 ms wait.

Expected:

```text
NOAA -> available
FEMA -> unavailable
NHC -> available
partial = true
```

Observed in Assignment 5: 7 expected records, FEMA unavailable, partial=true; see T3 and the raw evidence.

### 8.8 Security boundary

The prototype uses synthetic controlled data and does not require accounts or private disaster records. Source paths are selected from fixed configuration, not user input. Valuable assets are correct provenance and unchanged fixture files. The combined list checks source IDs, but malformed input/data, missing files and exception exposure are not fully handled. Authentication, untrusted external data, and production security remain excluded. The selected timeout leaves fixtures unchanged, as observed by automated hash checks.

---

## 9 Implementation and feasibility

### 9.1 Working end-to-end path

The walking skeleton is a Python CLI, not the planned web interface. A researcher enters a question; `main` calls `search_event`, which invokes `identify_event`, submits three `search_source` calls, reads the independent JSON files, validates source attribution, deduplicates the combined list, and returns the response to the text or JSON renderer. The selected timeout returns other source results rather than dropping the whole search. The JSON fixtures are read-only; no search history is saved.

```text
CLI -> identify_event -> threaded source search -> JSON fixtures
    <- response renderer <- combined records and statuses
```

### 9.2 Fixed corpus and supported events

Three synthetic source files, 10 records per source, 30 records total. These are not live or historical archive records; URLs use example.org, dates are illustrative, and actual archive collection/freshness is not measured.

| Event | NOAA IDs | FEMA IDs | NHC IDs |
| --- | --- | --- | --- |
| Hurricane Sandy | N001–N004 | F001–F003 | H001–H003 |
| Hurricane Katrina | N005–N006 | F004–F005 | H004–H005 |
| Hurricane Harvey | N007 | F006–F007 | H006 |
| Hurricane Ian | N008 | F008 | H007 |
| Camp Fire | N009 | F009 | H008–H009 |
| Northridge earthquake | N010 | F010 | H010 |

The additional configured alias is `Superstorm Sandy` -> `Hurricane Sandy`. The fixture version used on December 7, 2026 is identified by the SHA-256 hashes in Section 10. All six events have matches. The earlier illustrative FEMA count of two Sandy records was replaced by three when the fixed corpus and expected IDs were specified before running the tests.

### 9.3 Reproduction

From this A08 package, open `design 5 codes/` as the working directory. Use Python 3.10+ (observed on 3.14.7); no external packages, accounts or API keys are needed.

```powershell
python disaster_search.py "What information is available about Hurricane Sandy?"
python disaster_search.py "What information is available about Hurricane Sandy?" --slow-source FEMA --delay-ms 700
python -m unittest -v test_disaster_search
python benchmark_search.py
```

[README run instructions](design%205%20codes/README.md) | [Implementation](design%205%20codes/disaster_search.py) | [Automated tests](design%205%20codes/test_disaster_search.py) | [Benchmark](design%205%20codes/benchmark_search.py)

### 9.4 Earlier feasibility evidence

Design 3: 12/12 supported extraction cases and 3/3 unsupported questions were handled correctly in the earlier parser-only experiment. This was not a full search test or a measured comparison with spaCy.

[Feasibility output](evidence/feasibility-rule-based.txt) | [Feasibility script](feasibility_rule_based.py)

### 9.5 Implementation status

| Part | Status |
| --- | --- |
| Rule-based interpreter, CLI, search handler | Built; normal workload observed |
| Source access | Built shared adapter functions with three configured fixture files |
| Source validation and combined deduplication | Built; normal and timeout attribution observed; injected fault tests pending |
| Python standard library | Reused: argparse, json, pathlib, concurrent.futures, time, re, unittest |
| Archive data and delayed FEMA response | Simulated, not live |
| Browser, live adapters, full schema validation, stronger timeout, unique request IDs | Incomplete/deferred |
| External archive access and researcher validation | Not demonstrated; no verified real API contracts or user walkthrough yet |
| Automated tests and CI | Local 2/2 passed; GitHub Actions passed after directory correction |

### 9.6 Continuous integration

Workflow: [raed-design5-ci.yml](../../.github/workflows/raed-design5-ci.yml), located at the shared repository root. It checks out the repository, sets up Python 3.14 on Ubuntu, and executes `python -m unittest -v test_disaster_search` from `Raed/A08_Assignment1_DESIGN_package/design 5 codes`.

- Initial run failed with `ModuleNotFoundError: No module named 'test_disaster_search'` because the working directory was set to the parent A08 package. The first failed run is [recorded here](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/47896109714).
- I corrected the YAML working directory to include the `design 5 codes` subfolder and the subsequent run passed on December 7, 2026. This was a configuration correction, not a Python algorithm change.
- [Workflow run history](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/workflows/raed-design5-ci.yml). The exact successful run URL/commit and screenshot should be retained with the submission; the successful run was reported by me but its individual log/run ID is not recorded here.
- The initial run also reported a Node.js deprecation warning for the action versions. It was not the cause of the module import failure; update action versions during maintenance after verifying compatibility.

---

## 10 Testing and verification

### 10.1 Setup and tested revision

Tests were run on December 7, 2026, using Windows 11 (10.0.26200), Python 3.14.7, 12 logical CPUs, three JSON files and 30 synthetic records. The expected record identities are fixed in the automated and benchmark scripts. The tested revision is identified by these file SHA-256 hashes from the benchmark rather than an unverified Git commit:

```text
disaster_search.py eac6743543a31303f98bb732d5ef0900229b5641c13e4daea725219f26e2ff73
benchmark_search.py 608d72f2d430f61030e9c92397afbb6756a9b9921c28e2daf83ebf39521234bc
data/noaa_records.json 05f3dd1762da5048efc39ee5cfb5ee563c1072c766ba6ff4b804d0954dbd3f8e
data/fema_records.json ea3d2baccb51a5f1c76aaa1254edeb4ae87359777348efbc7d9c1c89018ca71d
data/nhc_records.json 5c8d934960698e0bc092eb2519c1ca16d67058de467a86d32c3129134375ced2
```

### 10.2 T1 — Normal Hurricane Sandy search (observed PASS)

**Requirements:** F1, F2, F3, C1.

Setup: all sources available, no injected delay.

Input: `What information is available about Hurricane Sandy?`.

Run the normal CLI command; compare source counts, IDs, interpreted event and partial flag to the fixed expected values.

| Check | Expected | Observed |
| --- | --- | --- |
| Event | Hurricane Sandy | Hurricane Sandy |
| NOAA | N001–N004 (4) | 4 correct IDs |
| FEMA | F001–F003 (3) | 3 correct IDs |
| NHC | H001–H003 (3) | 3 correct IDs |
| Combined | 10 records | 10 records |
| Partial | false | false |

First observed elapsed time: 158.17 ms (search call only). The evidence file was saved on a subsequent run, so its timing may differ. Automated CLI test checks full JSON response, exact IDs and unchanged fixture hashes.

[Raw normal test](design%205%20codes/evidence/normal-test.txt).

### 10.3 T2 — C1 attribution and duplicate handling (partially verified)

Expected: a repeated record key appears once in the combined list; a wrong-source record is rejected rather than relabeled; records sharing IDs across different sources remain separate.

The normal/adverse tests and benchmark confirmed exact source-labeled IDs, no unexpected duplicates in the clean fixtures and correct source statuses.

The code has combined-list source validation and deduplication, but no separate deliberately corrupted fixture, repeated-ID or cross-source collision test was run.

Next: create temporary fixture copies with these conditions, assert combined IDs, rejection count and validated source counts, and verify the original hashes stay unchanged. Full T2 remains pending.

### 10.4 T3 — One source unavailable (observed PASS)

**Requirements:** F4, C1.

Same query and corpus as T1. Inject a 700 ms FEMA delay with `--slow-source FEMA --delay-ms 700`; the wait timeout is 500 ms. Compare the returned IDs and availability status.

| Check | Expected | Observed |
| --- | --- | --- |
| NOAA | N001–N004 (4) | 4 correct IDs |
| FEMA | Unavailable; count null | Unavailable; JSON null verified by test |
| NHC | H001–H003 (3) | 3 correct IDs |
| Combined | 7 records | 7 records |
| Partial | true, identifies FEMA | true, identifies FEMA |

Observed elapsed time: 513.54 ms.

Caller message: `Results are partial because FEMA was unavailable.`

Automated test checked unchanged fixtures.

[Raw adverse test](design%205%20codes/evidence/adverse-test.txt).

### 10.5 T4 — Input boundaries (partially verified)

| Input | Expected | Evidence/status |
| --- | --- | --- |
| Exact Sandy question | Sandy | Observed pass |
| Superstorm Sandy | Sandy | Observed pass in benchmark |
| Case and whitespace variants | Canonical event | Observed pass in benchmark |
| Hurricane Sandy and Hurricane Katrina | ambiguous_input | Implemented; not run as dedicated test |
| Empty or no event | invalid_input / unsupported_input | Full path test pending |
| Unknown hurricane | unsupported_event | Known regex escaping defect; fix and test |

All-source failure and available-with-zero-matches also need controlled test cases. No claim that all boundary tests passed.

### 10.6 T5 — Benchmark and Q1 (observed)

The normal all-source search is the operational baseline. The comparison changes only FEMA's delay to 700 ms, using the same implementation and fixed 20 questions in each condition.

This answers the cost of tolerating the selected source failure; it is not a comparison between parser algorithms.

Questions cover all six supported events (five Sandy including alias/case/whitespace variants, three for each of the other five events).

[Exact workload and expected keys](design%205%20codes/benchmark_search.py).

Timing uses `perf_counter` immediately before `search_event` and ends when the response is returned. Units: milliseconds. The normal baseline ran first; no separate warmup. Checks compare event, unique expected IDs, source statuses/counts and partial flag.

| Measurement | Normal baseline | FEMA delayed |
| --- | ---: | ---: |
| Completed | 20/20 | 20/20 |
| Correct | 20/20 | 20/20 |
| Unsuccessful outcomes | 0 | 0 |
| Correct within 2,000 ms | 20/20 | 20/20 |
| Minimum (ms) | 1.15 | 502.27 |
| Maximum (ms) | 60.67 | 520.82 |
| Mean (ms) | 4.47 | 513.66 |
| Median (ms) | 1.51 | 515.03 |

Mean difference: 509.19 ms. The extra wait is consistent with the configured timeout.

Adverse correctness means correct *partial* results, not complete archive coverage.

Q1's numerical target (at least 19/20 correct normal searches within 2 seconds) was met for the local search operation.

The first baseline run took 60.67 ms; the cause of that higher measurement was not isolated.

Timing excludes CLI startup, text rendering, background worker completion and network access. The dataset is small and synthetic, the order is fixed, and only one environment/workload was measured. No real browser/end-to-end or live-source performance guarantee follows.

[Raw benchmark and environment/hash evidence](design%205%20codes/evidence/benchmark.txt).

### 10.7 Coverage and saved state

For Sandy, reachable-source coverage = returned expected IDs / expected IDs from responding sources; complete-fixture coverage = returned expected IDs / all expected IDs.

| Condition | Reachable-source coverage | Complete-fixture coverage |
| --- | --- | --- |
| Normal | 10/10 = 100% | 10/10 = 100% |
| FEMA delayed | 7/7 = 100% | 7/10 = 70% |

Two automated CLI tests passed locally, with fixture hashes unchanged before and after each search.

The clean saved run reported `Ran 2 tests in 1.720s`, `OK`.

[Raw automated tests](design%205%20codes/evidence/automated-tests.txt).

GitHub CI passed after fixing the workflow directory (Section 9.6). These checks do not validate actual archive completeness or freshness.

### 10.8 Evidence summary and correction plan

| Evidence | Status |
| --- | --- |
| Earlier parser feasibility | Observed, 12/12 supported, 3/3 unsupported |
| T1 and T3 | Observed pass |
| T2 and T4 | Partial evidence; dedicated faults/boundaries pending |
| T5 | Observed 40/40 correct outcomes across two conditions |
| Local automated tests | 2/2 passed |
| GitHub CI | Initial import failure; passed after path correction |

Next, fix unknown-event parsing, add explicit no-results/all-unavailable statuses and catch missing/malformed source files.

Add fault-injection and boundary tests. Replace timestamp IDs with unique IDs and implement a strict submission-based deadline; measure worker/CLI completion separately.

Keep this evidence unchanged, rerun tests and benchmark on the revised code, and record the new revision.

---

## 11 Operation, maintenance, and future work

### 11.1 Main risk

The biggest current risk is that controlled fixture data may not behave like real disaster-data archives.

Real sources may differ in metadata, APIs, dates, rate limits, latency, and availability.

**Response:** keep each source isolated behind its own adapter.

### 11.2 Timeout risk

The current configured future-collection timeout is 500 ms.

It should be configurable and revised after measurement.

### 11.3 Event-list maintenance

The supported event and alias list should remain separate from the search algorithm.

If the set becomes too large or wording becomes more flexible, reconsider the parser choice.

### 11.4 Attribution risk

C1 must be protected after any adapter change.

### 11.5 Duplicate/freshness risk

Current deduplication is request-local using `source_id + record_id`.

Permanent versioning and freshness become future concerns if caching is added.

### 11.6 Diagnosis

Useful diagnostics include:

```text
request_id
identified event
source_id
source status
match_count
rejected record count
partial status
elapsed time
```

### 11.7 Recovery

If one source fails, return available records and mark results partial.

If all sources fail, the intended behavior is `search_unavailable`; this is not yet implemented. Missing/malformed files currently may raise exceptions; restore the file and rerun.

If attribution is inconsistent, the combined-list algorithm rejects the bad record. Nested source records/counts still need validation.

### 11.8 Startup and recovery instructions

Open `design 5 codes/`, verify `python --version`, and check that `data/` contains all three JSON files.

Run the normal command in Section 9.3.

For a simulated timeout, remove the delay flags and retry; no data repair is needed.

For missing files, restore the original fixture and compare its hash with the benchmark.

Use `--json` for source statuses, record fields and rejection counts.

For CI import errors, check that the workflow at the repository root points to the exact nested working directory.

Run local tests before committing.

See [README](design%205%20codes/README.md).

### 11.9 Next actions and open question

Before the final design, prioritize the input/failure corrections and the tests described in Section 10.8.

During Semester II, first investigate one real source's metadata and access contract, then implement a dedicated adapter and test provenance, latency and missing-data behavior; next add a browser interface and measure the user-visible path.

Keep fixture tests as a repeatable regression suite.

**Focused open question:** Which real archive can be integrated first with stable event identifiers, provenance, and a documented timeout/error contract without overstating the completeness of the combined results?

---

## 12 Revision history, feedback response, and references

### 12.1 Revision history

| Revision date | Assignment | Change |
| :--- | :--- | :--- |
| November 5, 2026 | 1 | Defined user problem, scope, Hurricane Sandy example, and unavailable-source case |
| November 13, 2026 | 2 | Added F1–F4, C1, Q1, acceptance checks, and two parsing approaches |
| November 22, 2026 | 3 | Selected rule-based matching and added architecture/interface |
| November 22, 2026 | 3 | Recorded 12/12 and 3/3 feasibility evidence |
| November 30, 2026 | 4 | Added data records, ownership, persistence, and uniqueness |
| November 30, 2026 | 4 | Distinguished zero matches from unavailable |
| November 30, 2026 | 4 | Added pseudocode, sequences, overlap/retry behavior |
| November 30, 2026 | 4 | Added failures and misuse cases |
| November 30, 2026 | 4 | Added planned tests, fixed corpus, baseline, and measurement method |
| November 30, 2026 | 4 | Added maintenance risks and next actions |
| December 7, 2026 | 5 | Built CLI path, fixed corpus and source timeout; recorded T1/T3, benchmark, local tests, and CI directory correction |

### 12.2 Assignment 1 feedback response

**Researcher workflow:** still explicitly labeled an assumption needing validation.

**Useful result:** now defined using title, source/archive, URL, and date when available.

**Partial results:** zero matches and unavailable are now explicitly different.

**Concrete source set:** controlled NOAA, FEMA, and NHC identities are used for the first path.

### 12.3 Assignment 2 feedback response

**Known-event/ambiguous behavior:** defined supported-event, alias, ambiguous, unsupported, and unknown-event outcomes.

**Timeout:** proposed configurable 500 ms boundary added.

**Q1 corpus/workload:** planned 30-record corpus and fixed 20-query workload added.

**Parser comparison:** exact-name and alias cases measured; multiple-event, no-event and unknown-event boundaries remain planned for the full path. No spaCy benchmark was performed.

**Assignment 5 update:** six canonical events and one alias frozen for this fixture revision, 30 records and 20 fixed questions used, 500 ms wait demonstrated for delayed FEMA, reachable vs complete coverage measured. The actual researcher workflow and real archive freshness remain unvalidated. No new Assignment 3 or 4 instructor feedback is claimed here.

### 12.4 Feasibility evidence

Observed:

```text
Supported questions correct: 12/12
Unsupported questions correctly rejected: 3/3
```

[Rule-based feasibility test output](evidence/feasibility-rule-based.txt)

[`feasibility_rule_based.py`](feasibility_rule_based.py)

### 12.5 Unresolved items

1. Validate researcher workflow and useful real result fields with a documented walkthrough.
2. Fix unknown-event classification, strict deadlines, all-source failure, missing/malformed data, unique request IDs and nested source validation.
3. Complete T2/T4 and rerun evidence after changes.
4. Connect a real archive, document metadata/freshness and build the browser interface.
5. Measure actual user-visible latency and revisit the parser if more flexible questions are required.

### 12.6 Assistance and reuse

AI assistance helped organize the design, draft diagrams and examples, prepare the feasibility script, CLI implementation, fixtures, automated tests, benchmark, README and CI configuration.

I ran the normal/adverse tests, benchmark and local automated tests on my computer, uploaded the files and corrected the CI working directory.

The actual observations are separated from the proposed behavior. The data are synthetic; no live archive records or researcher validation are claimed.

### 12.7 References

1. **National Science Foundation.**  
   *Category III: AI-Driven National Synthesis Hub for Convergent Disaster Research and Intelligence.*  
   NSF Award 2609535.  
   https://www.nsf.gov/awardsearch/show-award?AWD_ID=2609535

2. **World Wide Web Consortium (W3C).**  
   *Data Catalog Vocabulary (DCAT) — Version 3.*  
   https://www.w3.org/TR/vocab-dcat-3/

3. **spaCy.**  
   *English Trained Pipelines.*  
   https://spacy.io/models/en/

4. **spaCy.**  
   *Linguistic Features and Named Entity Recognition.*  
   https://spacy.io/usage/linguistic-features

5. **CSC 59866 course materials.**  
   *Software Project Design Handbook, Design Checkpoints, and Design Document Template.*  
   Fall 2026.

### 12.8 Supporting files and evidence

```text
A08_Assignment1_DESIGN_package/
    DESIGN.md
    feasibility_rule_based.py
    assets/workflow.png
    evidence/feasibility-rule-based.txt
    design 5 codes/
        README.md
        disaster_search.py
        benchmark_search.py
        test_disaster_search.py
        data/noaa_records.json
        data/fema_records.json
        data/nhc_records.json
        evidence/normal-test.txt
        evidence/adverse-test.txt
        evidence/benchmark.txt
        evidence/automated-tests.txt
```

The CI workflow resides at the repository root, not in this package. See Section 9.6 for the workflow and run history. Preserve the successful run screenshot and direct run URL when available. Earlier design and current implementation evidence are kept separately to support reproduction.
