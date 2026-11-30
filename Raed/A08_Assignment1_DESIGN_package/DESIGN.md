# Plain-Language Disaster Archive Search Design

**Author:** Raed Jaber  
**Course:** CSC 59866  
**Project:** A08 — Discovery Across Independent Research Data Repositories  
**Narrowed project:** Plain-Language Search Across Disaster Data Archives  
**Based on:** NSF Project 10, Award 2609535  
**Current assignment:** Assignment 4 — Data, Algorithms, Failures, and Test Planning  
**Last updated:** November 30, 2026  

## Progress note

For Assignment 4, I expanded the design from architecture into concrete data, algorithms, failure behavior, and planned tests. I defined the records used by `search_event`, including request, disaster record, source result, and final response structures. I also clarified the difference between zero matches and an unavailable source, added source ownership and uniqueness rules, and defined `source_id + record_id` as the record identity used to preserve source attribution. The search algorithm now describes normal, interrupted, duplicate, and overlapping-request behavior. I added adverse scenarios, misuse cases, a planned timeout demonstration, and test specifications with expected outcomes written before execution. Earlier feedback was incorporated by defining useful result fields, ambiguous and unsupported input behavior, a fixed fixture corpus, and a proposed timeout. The main unresolved issue is how closely controlled fixtures will represent real disaster-data sources.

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

Q1 is still a **proposed target** and has not yet been measured for the complete end-to-end search path.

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

Example alias under consideration:

```text
Superstorm Sandy -> Hurricane Sandy
```

---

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
    A[Disaster Source A]
    B[Disaster Source B]
    C[Disaster Source C]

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
    UI[Web Search Interface]
    H[Search Handler]
    Q[Query Interpreter]
    SC[Source Coordinator]
    A[NOAA Adapter]
    B[FEMA Adapter]
    C[NHC Adapter]
    N[Result Normalizer and Aggregator]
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

- **Web Search Interface:** accepts the question and displays the outcome.
- **Search Handler:** coordinates one complete request.
- **Query Interpreter:** identifies one supported disaster event.
- **Source Coordinator:** sends the event to each configured adapter.
- **Source Adapter:** searches one source and preserves its identity.
- **Result Normalizer and Aggregator:** validates, normalizes, deduplicates, combines, and records source status.

### 4.4 Saved state

Persistent prototype data may include supported events, aliases, source configuration, fixture records, and test data.

Temporary state includes request ID, interpreted event, source results, combined records, and partial status.

### 4.5 Where parts run

The initial interface, search service, and fixtures can run on the same development computer.

### 4.6 Build, reuse, and simulate

**Build:** interface, query interpreter, handler, coordinator, adapters, normalization, aggregation, and failure behavior.

**Reuse:** Python, standard libraries, JSON.

**Simulate:** first source integrations with controlled fixture data.

---

## 5 Component design and interfaces

### 5.1 Component responsibility table

| Component | Responsibility | Input | Output |
| :--- | :--- | :--- | :--- |
| Web Search Interface | Accept question and display outcome | User text | Search request and rendered response |
| Search Handler | Coordinate search | `SearchRequest` | `SearchResponse` |
| Query Interpreter | Identify supported event | Query + config | Canonical event or input error |
| Source Coordinator | Search all configured sources | Event | `SourceResult` values |
| Source Adapter | Search one source | Event | `SourceResult` |
| Result Normalizer and Aggregator | Validate and combine | Source results | Combined records and status |
| Configuration | Store event/source/timeout settings | Config data | Read-only config |

### 5.2 Critical operation — `search_event`

**Linked requirements:** F1, F2, F3, F4, C1.

Input:

```json
{
  "request_id": "REQ-001",
  "query": "What information is available about Hurricane Sandy?"
}
```

Defined outcomes include:

| Condition | Result |
| :--- | :--- |
| Empty question | `invalid_input` |
| No supported event | `unsupported_input` |
| Unknown event | `unsupported_event` |
| More than one supported event | `ambiguous_input` |
| Valid event, no records | `no_results` |
| One source unavailable | Partial response |
| All sources unavailable | `search_unavailable` |

---

## 6 Data structure design

The prototype uses four main record types:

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

Original source records remain owned by their source.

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
10. A duplicate `source_id + record_id` appears at most once.

---

## 7 Algorithm design and execution

### 7.1 Main pseudocode

```text
FUNCTION search_event(request):

    IF request.query is empty:
        RETURN invalid_input

    interpretation = identify_event(request.query)

    IF interpretation contains more than one supported event:
        RETURN ambiguous_input

    IF interpretation is unsupported:
        RETURN unsupported_input or unsupported_event

    event = interpretation.event
    source_results = empty list

    FOR each configured source:
        result = search_source_with_timeout(source, event)
        ADD result to source_results

    combined_records = empty list
    seen_record_keys = empty set

    FOR each source_result in source_results:

        IF source_result.status = available:

            FOR each record in source_result.records:

                IF record.source_id != source_result.source_id:
                    REJECT record
                    CONTINUE

                key = record.source_id + ":" + record.record_id

                IF key is not in seen_record_keys:
                    ADD record to combined_records
                    ADD key to seen_record_keys

    partial = FALSE

    FOR each source_result in source_results:
        IF source_result.status = unavailable:
            partial = TRUE

    RETURN SearchResponse
```

### 7.2 Source search

```text
FUNCTION search_source_with_timeout(source, event):

    START source search

    WAIT until source responds
    OR configured timeout is reached

    IF source responds:
        normalize records
        RETURN available SourceResult

    ELSE:
        RETURN unavailable SourceResult
```

The current proposed local timeout is **500 ms** and remains provisional.

### 7.3 Normal sequence

```mermaid
sequenceDiagram
    actor R as Researcher
    participant UI as Web Interface
    participant H as Search Handler
    participant Q as Query Interpreter
    participant SC as Source Coordinator
    participant A as NOAA Adapter
    participant B as FEMA Adapter
    participant C as NHC Adapter
    participant N as Aggregator

    R->>UI: Hurricane Sandy question
    UI->>H: SearchRequest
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
    participant UI as Web Interface
    participant H as Search Handler
    participant Q as Query Interpreter
    participant SC as Source Coordinator
    participant A as NOAA Adapter
    participant B as FEMA Adapter
    participant C as NHC Adapter
    participant N as Aggregator

    R->>UI: Hurricane Sandy question
    UI->>H: SearchRequest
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

Separate `request_id` values keep overlapping requests separated.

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

The system does not claim zero results.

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

For Assignment 5, FEMA will be intentionally delayed beyond the configured timeout.

Expected:

```text
NOAA -> available
FEMA -> unavailable
NHC -> available
partial = true
```

Actual evidence is not yet available.

### 8.8 Security boundary

The prototype uses public/controlled data and does not require accounts or private disaster records. It still validates input, protects source attribution, keeps the configured source set under system control, and avoids unnecessary internal-error exposure.

---

## 9 Implementation and feasibility

### 9.1 Smallest implementation path

```text
Researcher enters question
        ↓
Query Interpreter identifies event
        ↓
Source Coordinator searches 3 controlled sources
        ↓
Adapters return records/status
        ↓
Normalizer/Aggregator validates and combines
        ↓
Web Interface displays results/status
```

### 9.2 Initial source set and corpus

```text
NOAA
FEMA
NHC
```

Planned corpus:

```text
10 NOAA records
10 FEMA records
10 NHC records
30 total
```

### 9.3 Implementation order

1. Finalize supported events and aliases.
2. Create three JSON fixture files.
3. Create one adapter per source.
4. Add source-result validation.
5. Add normalization and aggregation.
6. Connect through `search_event`.
7. Add simple interface.
8. Add timeout behavior.
9. Run planned tests.

### 9.4 Existing feasibility evidence

Observed:

```text
Supported questions correct: 12/12
Unsupported questions correctly rejected: 3/3
```

Raw evidence:

[Rule-based feasibility test output](evidence/feasibility-rule-based.txt)

Script:

[`feasibility_rule_based.py`](feasibility_rule_based.py)

This supports the parser choice only.

### 9.5 Current implementation status

| Part | Status |
| :--- | :--- |
| Rule-based extractor | Implemented and observed |
| Event configuration | Partially defined |
| Fixed 30-record fixture | Planned |
| NOAA adapter | Planned |
| FEMA adapter | Planned |
| NHC adapter | Planned |
| Normalization | Planned |
| Aggregation | Planned |
| Duplicate handling | Designed |
| Timeout handling | Designed, not validated |
| Web interface | Planned |
| Full search path | Planned |
| Q1 measurement | Planned |
| Adverse demonstration | Planned for Assignment 5 |

---

## 10 Testing and verification

The tests below are **planned** unless labeled observed.

### 10.1 Fixed test environment

Planned:

```text
3 controlled sources
10 records per source
30 records total
```

Expected matching IDs will be manually labeled before testing.

### 10.2 T1 — Normal Hurricane Sandy search

**Requirements:** F1, F2, F3.

**Input**

```text
What information is available about Hurricane Sandy?
```

**Expected**

- identify Hurricane Sandy,
- search all three sources,
- return expected Sandy records,
- exclude nonmatching records,
- preserve source IDs,
- `partial = false`.

### 10.3 T2 — C1 attribution and duplicate handling

**Setup**

```text
NOAA:001
FEMA:001
```

Both remain separate.

Repeated `NOAA:001` appears once.

A record whose `source_id` does not match its containing `SourceResult` is rejected.

### 10.4 T3 — One source unavailable

**Requirements:** F4 and C1.

**Setup**

```text
NOAA -> responds
FEMA -> delayed beyond timeout
NHC -> responds
```

**Expected**

```text
NOAA: available
FEMA: unavailable
NHC: available
partial = true
```

FEMA must not be shown as zero matches.

### 10.5 T4 — Input boundaries

| Input | Expected |
| :--- | :--- |
| Exact Sandy question | `Hurricane Sandy` |
| Superstorm Sandy alias | `Hurricane Sandy`, if enabled |
| Sandy and Katrina | `ambiguous_input` |
| No event | `unsupported_input` |
| Unknown event | `unsupported_event` |

### 10.6 T5 — Q1 timing

**Baseline**

```text
3 local fixture sources
30 total records
all sources available
no artificial delay
fixed 20-query workload
same development computer
```

**Units:** milliseconds.

**Procedure**

1. Start timer before `search_event`.
2. Run complete normal path.
3. Stop when `SearchResponse` is ready.
4. Record elapsed time.
5. Record correctness.
6. Record whether time is `<= 2000 ms`.

Q1 passes if at least 19 of 20 correct outcomes complete within 2 seconds.

### 10.7 Result coverage

```text
returned expected records
------------------------- × 100
total expected records
```

For partial searches, report both reachable-source coverage and complete-fixture coverage.

### 10.8 Evidence status

| Evidence | Status |
| :--- | :--- |
| 12/12 supported extraction | Observed |
| 3/3 unsupported rejection | Observed |
| T1 normal full search | Planned |
| T2 C1 test | Planned |
| T3 unavailable-source test | Planned |
| T4 boundary test | Planned |
| T5 timing test | Planned |
| Coverage measurement | Planned |

---

## 11 Operation, maintenance, and future work

### 11.1 Main risk

The biggest current risk is that controlled fixture data may not behave like real disaster-data archives.

Real sources may differ in metadata, APIs, dates, rate limits, latency, and availability.

**Response:** keep each source isolated behind its own adapter.

### 11.2 Timeout risk

The current proposed timeout is 500 ms.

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

If all sources fail, return `search_unavailable`.

If attribution is inconsistent, reject the bad record.

### 11.8 Main unresolved issue

> How closely will the controlled source fixtures and adapters represent real disaster-data sources well enough for the prototype results to guide Semester II integration?

### 11.9 Next actions

1. Freeze supported events and aliases.
2. Create the fixed 30-record fixture.
3. Label expected Sandy matches.
4. Implement adapters.
5. Implement aggregation.
6. Connect `search_event`.
7. Add controlled timeout.
8. Run planned tests.
9. Prepare Assignment 5 adverse demonstration.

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

### 12.2 Assignment 1 feedback response

**Researcher workflow:** still explicitly labeled an assumption needing validation.

**Useful result:** now defined using title, source/archive, URL, and date when available.

**Partial results:** zero matches and unavailable are now explicitly different.

**Concrete source set:** controlled NOAA, FEMA, and NHC identities are used for the first path.

### 12.3 Assignment 2 feedback response

**Known-event/ambiguous behavior:** defined supported-event, alias, ambiguous, unsupported, and unknown-event outcomes.

**Timeout:** proposed configurable 500 ms boundary added.

**Q1 corpus/workload:** planned 30-record corpus and fixed 20-query workload added.

**Parser comparison:** exact-name, alias, multiple-event, no-event, and unknown-event cases added.

### 12.4 Feasibility evidence

Observed:

```text
Supported questions correct: 12/12
Unsupported questions correctly rejected: 3/3
```

[Rule-based feasibility test output](evidence/feasibility-rule-based.txt)

[`feasibility_rule_based.py`](feasibility_rule_based.py)

### 12.5 Unresolved items

1. Researcher workflow still needs direct validation.
2. Final event/alias list is not frozen.
3. Exact 30-record fixture is not yet created.
4. Source adapters are not implemented.
5. 500 ms timeout is not validated.
6. Adverse demonstration is not yet run.
7. Exact 20-query workload is not yet executed.
8. Real-source integration is not demonstrated.
9. Fixture behavior may differ from real archive behavior.

### 12.6 Assistance and reuse

AI assistance was used to help organize the design, draft diagrams/examples, prepare the feasibility-test script, structure pseudocode, and clarify planned tests.

I ran the Design 3 feasibility experiment in my own development environment and saved the observed output in the `evidence` folder.

Planned Assignment 4 tests are not represented as completed results.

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
DESIGN.md
feasibility_rule_based.py

assets/
    workflow.png

evidence/
    feasibility-rule-based.txt
```

The Design 3 feasibility output is **observed evidence**.

The Assignment 4 normal, correctness, timeout, coverage, and Q1 tests are currently **planned**.
