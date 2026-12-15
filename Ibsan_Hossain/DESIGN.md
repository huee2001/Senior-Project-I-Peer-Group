# Distributed Data Migration System Design

**Author:** Ibsan Hossain  
**Course:** CSC 59866  
**Selected project and option:** B2 - Reliable Data Exchange for Integrated Justice Records; generalized as a data-migration system  
**Current assignment:** 6 - Final reconciled design and continuation package  
**Assignment 6 presentation:** December 14, 2026, 6:30 p.m.  
**Last updated:** December 14, 2026  
**Document status:** Final Semester I design package; working evidence preserved and Semester II continuation plan added

# Progress note

For Assignment 6, I reconciled all twelve sections around the Semester I implementation, the recorded evidence, and the instructor feedback received after Assignment 3. The supported path remains synthetic employee records -> 100-row batches -> one or two worker processes -> serialized SQLite batch transactions -> reconciliation. The normal 1,000-row run and the B0004 row-37 rollback/retry test remain the main observed correctness evidence, and the recorded CI check passed both automated tests. The 100,000-row benchmark is preserved honestly: two workers were 2.50% slower at the median, so the proposed 25% improvement was not met in this prototype. Assignment 3 feedback is now explicitly resolved where possible: the alternatives are compared using the same application-work standard, persistent state ownership is named, the batch response shape is consistent, and the committed-but-reply-lost recovery rule is specified using the saved batch record. The repository now has one current `DESIGN.md`; the older competing design drafts named in the feedback are no longer present. No new instructor or peer feedback was received after Assignment 5. Section 11 adds diagnosis, recovery, PostgreSQL change impact, Semester II milestones with dependencies and completion criteria, and responsible-design risks. PostgreSQL, the web upload/mapping interface, concurrent destination writes, and file-based change tracking remain Semester II work.

# Contents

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
- [11 Operation maintenance and future work](#11-operation-maintenance-and-future-work)
- [12 Revision history and references](#12-revision-history-and-references)

# 1 Problem research and scope

## Problem and affected people

The problem I am investigating is how to move a large amount of structured data from an older system into a replacement system quickly and correctly when the two systems may organize their data differently and the original data may continue changing during the migration. Dividing the processing work among multiple workers may improve speed, but it also introduces correctness problems because the system must make sure records are not skipped, duplicated, incorrectly transformed, or partially committed when work is divided or retried.

The people most directly affected are employees responsible for migration work, database administrators, developers, and data engineers. Organizations are also affected because migrated records may support daily operations, reporting, auditing, and other business functions.

The Los Angeles County Sheriff's Department Integrated Justice Information System opportunity provides a real example. The County's migration requirements include data mappings, transformation logic, an initial full upload, incremental catch-up migrations, validation, reconciliation, and an audit trail. These requirements show why migration involves more than copying data once.

[Los Angeles County Sheriff's Department - Integrated Justice Information System, Exhibit A: Statement of Work](https://lasd.org/wp-content/uploads/2026/10/Solicitations_RFP712-SH_4_ExhA_100126.pdf)

| Stakeholder | Current task | Main need |
|---|---|---|
| Migration employee or operator | Move structured records from an old system to a replacement system | A clear migration process, visible progress, and useful error reporting |
| Database administrator | Check and protect destination data | Correct and complete migrated records |
| Developer or data engineer | Define mappings, transformations, and migration logic | A process that is understandable, repeatable, and testable |
| Organization replacing a system | Move to the new system without losing important information | Accurate data and less repeated migration work |

## Current workflow

A representative migration begins by exporting structured data from the old system. A migration employee or developer inspects the source fields and determines how they correspond to the fields expected by the new system. Required transformations are defined, the data is processed and loaded into the destination, and the migrated records are checked. If records are incorrect or the original data changes before final cutover, part of the migration may need to be repeated.

The difficulty occurs when the old and new schemas do not match directly, when the amount of data is large enough that processing becomes slow, when a worker or database operation fails, or when source records change after part of the migration has already been completed.

The distributed part of this project focuses on the processing and loading stage. Instead of sending every record through one worker, the migration can be divided into smaller batches that are assigned to multiple workers. This creates the main correctness question: how can work be divided without creating missing records, duplicate records, incorrect destination values, or partially completed batches?

## Concrete scenario

**Illustrative scenario, not an observed incident:** Suppose an organization needs to migrate five million employee records. The old file contains `employee_number`, `full_name`, and `hire_date`, while the new system expects `employee_id`, `first_name`, `last_name`, and `start_date`.

The user needs to map the old fields to the new schema. After the mapping is confirmed, the migration system processes the data and loads it into the destination. With a large dataset, a single processing path may be slow, so the work can be divided among multiple workers. The system should also show progress and report records or batches that fail.

The larger product must also handle a later version of the source data. If a newer file contains records that changed after the initial migration, the system should be able to identify the new or changed records instead of processing every unchanged record again.

For the first working prototype, this scenario is intentionally reduced to 1,000 synthetic employee rows so the core behavior can be tested before the web interface and change-tracking layer are added.

Example source data:

```text
employee_number,full_name,hire_date
E101,Ava Chen,2021-05-10
E102,Marcus Lee,2020-09-01
```

Example destination data:

```text
employee_id,first_name,last_name,start_date
E101,Ava,Chen,2021-05-10
E102,Marcus,Lee,2020-09-01
```

The first prototype uses this fixed mapping:

- `employee_number` -> `employee_id`
- `full_name` -> `first_name` and `last_name`
- `hire_date` -> `start_date`

The 1,000 records are divided into batches of 100 rows. Two workers can process different batches at the same time.

Each source ID must eventually be accounted for as either:

1. loaded exactly once with the approved mapped values, or
2. rejected with a documented reason.

For the first version, a name must fit the supplied splitting rule. If a name cannot be split into one first name and one last name, the row is rejected for review instead of the system guessing a missing value.

## Evidence

The LA County statement of work requires an initial full data upload, later catch-up migrations, mappings, transformation rules, validation, reconciliation, and audit information. This supports the need to account for records during migration and deal with later source changes rather than only reporting that one file was processed.

Apache Spark provides an existing example of dividing larger processing work into tasks that can be executed by multiple workers. My project is not attempting to recreate Spark. Spark helps show that work division is an established approach, while my project focuses on a smaller migration-specific system that combines mapping, distributed processing, destination correctness, monitoring, and later file-based change tracking.

[Apache Spark - Cluster Mode Overview](https://spark.apache.org/docs/latest/cluster-overview.html)

## Assumptions

- CSV will be the first supported structured input format.
- Each source record has a usable key, such as `employee_number`, so records can be identified across processing and later file versions.
- The destination schema and required fields are known before mapping begins.
- The first version supports a limited set of transformations such as renaming fields, splitting a value, and formatting dates.
- Synthetic data is sufficient for design and testing, so real LA County records are not required.
- Multiple worker processes may run on one physical computer during development.
- PostgreSQL is the planned destination database.
- A web interface will be part of the completed Semester II product, even though the first core prototype can temporarily use fixed input and mapping to test distributed behavior.
- The exact web framework and the detailed change-tracking data structures can be finalized later.

## Completed Semester I contribution

During Semester I, I defined and implemented a bounded core migration capability that the Semester II system can continue. The implemented path uses synthetic employee records with the same fields as the planned CSV input, one fixed mapping, batches of at most 100 rows, one or two worker processes for transformation, transactional destination loading in SQLite, controlled failure/retry behavior, and final reconciliation.

The completed Semester I contribution establishes the core correctness boundary before the larger product is connected. It demonstrates that a normal 1,000-row run can be fully reconciled and that a selected pre-commit batch failure can roll back to zero final rows and be retried without duplicate destination IDs.

The web upload/mapping interface, PostgreSQL destination, concurrent destination writers, richer monitoring, and limited file-based change detection are not claimed as implemented Semester I behavior. They remain part of the Semester II continuation plan in Section 11.

## Semester II scope

The larger Semester II goal is to implement a working general-purpose **web-based data-migration product**.

A user will be able to:

1. upload structured source data through a web interface,
2. view the source fields,
3. map source fields to the required destination schema,
4. start the migration,
5. have the migration divided into smaller jobs and processed by multiple workers,
6. load accepted transformed records into PostgreSQL,
7. monitor migration progress and see failed records, failed batches, worker errors, or database errors,
8. review a final migration and reconciliation report, and
9. provide a newer version of the source file so the system can identify new or changed records without repeating all unchanged work.

CSV will be the initial structured input format. The design should keep input parsing separate enough that another structured format, such as JSON, can be added later without redesigning the entire pipeline.

The monitoring feature is part of the final product. It is intended to report migration progress, worker or database failures, rejected records, failed batches, and the final result to the user.

The change-tracking feature will be limited to file-based input. It is not intended to recreate a complete database Change Data Capture platform.

## Exclusions

The overall project does not include:

- real LA County records or development of the complete LA County justice system,
- support for every possible database, file type, or transformation language,
- enterprise authentication,
- production cloud deployment,
- multi-datacenter operation,
- claims that a classroom prototype provides production-scale fault tolerance, or
- a complete transaction-log Change Data Capture platform such as Debezium.

The web interface, monitoring, and limited file-based change tracking are **not exclusions**. They remain part of the larger Semester II product, although they do not all need to be implemented in the first core prototype.

![Current data-migration workflow](assets/workflow.png)

*Figure 1. Current data-migration workflow.*

# 2 Requirements and system specification

The requirements below describe the **completed Semester II system**. The first working prototype implements only the smaller subset needed to prove the core distributed-processing and correctness path.

**F** means functional requirement, **C** means correctness requirement, and **Q** means quality requirement.

| ID | Required behavior and conditions | Acceptance check | Design and test reference |
|---|---|---|---|
| F1 | The completed system must accept a valid CSV file through the web interface, identify its source fields, and reject an unsupported or malformed input before migration begins. | Upload a valid CSV and confirm that its field names are shown. Then provide an invalid input and confirm that migration does not begin. | Sections 4-6 |
| F2 | Before migration begins, the user must be able to map the required source fields to the fields expected by the destination schema. | Using the employee example, map `employee_number`, `full_name`, and `hire_date` to the required destination fields and confirm that the approved mapping is saved for the run. | Sections 4-6 |
| F3 | After the mapping is confirmed, the system must divide the migration into batches and process the source records through one or more workers while producing records that follow the destination schema. It must identify records or batches that fail. | Run a known synthetic dataset, confirm the expected batches are created, and compare successful and failed results with the expected output. | Sections 4-7; T1 |
| F4 | The user must be able to monitor migration status and errors and view a final summary containing total, completed, rejected/failed, missing, and duplicate results. | Run a controlled migration and confirm that progress/error information changes during processing and that the final totals match the actual results. | Sections 4-7; T1 and T3; final status in Section 10 |
| F5 | When a newer version of previously migrated source data is provided, the completed system should identify new or changed records so unchanged records do not need to be processed again. | Use an original file and a second version containing an unchanged record, a changed record, and a new record. Confirm that the changed and new records are identified for later processing. | Later Semester II |
| C1 | Every record reported as successfully migrated must match the approved field mapping and transformation rules and must be accounted for exactly once. | Compare the source IDs, rejected IDs, and destination records with known expected results. | Sections 6-7; T1 and T3 |
| C2 | One initial migration failure unit is one batch of at most 100 rows. If a worker or database failure occurs before commit, zero destination rows from that batch are committed. A successful retry must not create duplicate IDs. | Simulate a failure after writing row 37 of a 100-row batch but before commit. Confirm that 0 rows remain after rollback. Retry the complete batch and confirm all expected IDs appear once. | Sections 7-10; T3 |
| Q1 | **Proposed target:** On the same computer, the same 100,000-row synthetic employee workload and transformations will be run five times with one worker and five times with exactly two workers. After resetting the destination between runs, the median two-worker throughput should be at least 25% higher in records per second while still satisfying C1 and C2. | Record elapsed time and throughput for every run. Compare the median one-worker and two-worker results and perform reconciliation after each run. | Section 10; initial SQLite benchmark completed, target not met; PostgreSQL evaluation planned |

## Semester I implementation subset

The implemented Semester I prototype concentrates on the part of the requirements needed to test the distributed migration path:

- generated in-memory employee records with the same fields as the planned CSV input,
- one fixed employee mapping instead of interactive web mapping,
- 100-row batches,
- one-worker and two-worker execution modes,
- SQLite as the temporary local destination,
- row rejection logic,
- batch rollback/retry behavior,
- command-line batch/final status information, and
- reconciliation for loaded, rejected, missing, duplicate, and mismatched records.

CSV file import is not exposed through the current CLI. PostgreSQL, the web upload/mapping interface, and F5 change tracking are deferred to Semester II.

## Inputs and outputs

Ordinary input:

```text
employee_number,full_name,hire_date
E101,Ava Chen,2021-05-10
E102,Marcus Lee,2020-09-01
```

Expected destination data:

```text
employee_id,first_name,last_name,start_date
E101,Ava,Chen,2021-05-10
E102,Marcus,Lee,2020-09-01
```

Example mapping error in the completed web system:

If the destination requires `employee_id` but the user does not map any source field to it, the system should identify the missing required mapping and prevent the migration from starting.

Example row-level transformation error in the first prototype:

```text
employee_number,full_name,hire_date
E103,Cher,2022-04-18
```

Under the first name-splitting rule, `Cher` does not provide the expected first-name and last-name pair. The system should not guess a last name. `E103` should be rejected with a reason such as `name_split_rule` and included in the monitoring/reconciliation result.

## Constraints

- The project is completed by one student, so the system must remain small enough to design, build, and test during the course.
- CSV is the first supported input format.
- PostgreSQL is the planned destination database.
- The project must run and be testable on the available computer.
- Multiple worker processes may run on one computer during development, but this is not described as equivalent to a production multi-machine distributed system.
- Only public documentation and synthetic data are used.
- Production cloud deployment, enterprise authentication, and a complete Change Data Capture system are outside the project scope.

# 3 Alternatives and selected solution

The alternatives are compared against the same overall migration product. **All three approaches still need the same surrounding application work** for web upload, user-approved mapping, user-facing monitoring, reconciliation, and file-based change tracking. The main difference is how the processing stage is implemented. This corrects the Assignment 3 comparison feedback so the custom option is not given credit for application features that would also have to be built around the baseline or Spark.

| Approach | Processing behavior | Application work still required | Main limitation |
|---|---|---|---|
| Single-worker ETL baseline | One worker reads, transforms, loads, and reconciles records sequentially. It provides the Q1 baseline. | Build the web upload/mapping layer, progress/error reporting, reconciliation presentation, and file-based change tracking around the sequential processor. | Processing is sequential and may become slow for larger datasets. |
| Custom multi-worker migration system | The application divides migration work into batches and transforms batches with multiple worker processes. | Build the same web upload/mapping, user-facing monitoring, reconciliation presentation, and file-based change tracking, plus custom batch coordination/retry logic. | The project must implement and verify worker coordination, batch identity, retries, duplicate prevention, and safe destination writes. |
| Apache Spark | Spark supplies a mature parallel-processing engine for the transformation stage. | Build the same migration application layer for upload/mapping, user-facing monitoring, destination rules, reconciliation, and file-based change tracking, then integrate that layer with Spark. | Spark adds framework/deployment complexity and can hide the small coordination mechanisms this project is intended to study. |

## Comparison against the same requirements

| Requirement area | Single-worker baseline | Custom multi-worker system | Apache Spark |
|---|---|---|---|
| F1-F2: web input and field mapping | Requires migration-application UI and validation work. | Requires the same UI/validation work; it connects to the custom coordinator. | Requires the same UI/validation work in an application layer around Spark. |
| F3: processing | Sequential transformation/loading path. | Custom batch splitting and multi-worker transformation. | Spark supplies parallel task execution, but migration-specific transforms and destination rules still must be configured. |
| F4: progress/error monitoring | Requires application monitoring/reporting work. | Requires the same user-facing monitoring work plus coordinator/batch state reporting. | Requires the same user-facing monitoring work plus translation of Spark/job state into migration-specific status. |
| F5: file-based change detection | Requires application change-detection logic. | Requires the same change-detection logic in the custom application. | Requires the same change-detection logic before or around Spark processing. |
| C1-C2: correctness and failure behavior | Simpler because work is sequential, but transactions, uniqueness, rejection accounting, and reconciliation are still required. | Requires those same migration rules plus explicit batch identity, retry, and concurrency rules. | Requires those same migration rules plus careful integration with Spark task retries and destination transactions. |
| Q1: throughput comparison | Baseline only. | Initial SQLite comparison measured a 2.50% decrease with two workers; PostgreSQL evaluation remains planned. | Parallel execution is available, but whether it benefits this bounded workload would still need an equal-workload benchmark. |

## Selected solution

The selected solution is the **custom multi-worker migration system inside the larger web-based migration product**.

The single-worker version remains the baseline for comparison. Apache Spark remains an existing distributed alternative but is not selected for the first implementation.

This choice preserves the original project goal: building my own migration application with web-based upload and mapping, distributed processing, monitoring/error reporting, reliable PostgreSQL loading, reconciliation, and limited file-based change detection. At the same time, it lets the first implementation focus on the worker-coordination and correctness problem rather than hiding that behavior behind a larger framework.

## Decision 1 - Custom multi-worker pipeline instead of Spark

**Context and requirement:**  
F3 and Q1 require a worker-based migration path and a comparison between sequential and parallel processing. The completed system also needs the migration-specific behavior in F1, F2, F4, and F5.

**Options:**

1. one sequential worker,
2. a custom two-worker process pool for the first distributed version, or
3. Apache Spark.

**Decision and reason:**  
Use a custom Python multi-worker pipeline, beginning with exactly two workers. Keep one-worker mode as the baseline.

This lets the project directly investigate worker assignment, batch results, retries, reconciliation, and monitoring while still fitting inside the larger web-based migration application.

**Consequences:**  
The design must implement its own batch coordination and failure handling. It does not receive Spark's full scheduling features. However, the important migration behavior remains visible and testable, and the web/mapping/monitoring layers can connect directly to the custom coordinator.

**Status and revisit condition:**  
Accepted for the first implementation. Reconsider Spark or another framework if later work requires multi-machine scale or the custom coordinator becomes too limited.

## Decision 2 - 100-row batches as the initial failure unit

**Context and requirement:**  
C2 previously referred to a general "unit of migration work." The design needs one exact unit so that a worker/database failure has one expected destination state.

**Options:**

1. commit every row separately,
2. use a 100-row batch as the transaction unit, or
3. use the entire input file as one transaction.

**Decision and reason:**  
Use a batch of at most 100 rows as the initial failure and transaction unit.

The worker processes the batch and writes accepted destination rows within one transaction. If the batch fails before commit, none of those writes should remain committed.

**Consequences:**  
A failed batch may require reprocessing up to 100 rows, but the recovery rule is simple: the batch either committed or it did not. A normal row rejection is different from a batch failure. A rejected row is recorded with a reason while other valid rows in a successfully completed batch can still be committed.

**Status and revisit condition:**  
Accepted for the first path. Reconsider the batch size after performance and resource measurements.


# 4 Architectural design

The long-term Semester II architecture still includes the web UI, interactive mapping, PostgreSQL, monitoring, reconciliation, and later file-based change tracking. The implemented Semester I prototype contains only the smallest working path needed to exercise F3, part of F4, C1, and C2.

## Target Semester II architecture

![Target Semester II system architecture](assets/architecture_view.png)

*Figure 2. Target Semester II system architecture.*

## Implemented Semester I working path

The implemented walking skeleton is smaller than Figure 2:

```text
synthetic input -> batch splitter -> worker process(es) transform rows
                -> coordinator writes one batch transaction to SQLite
                -> reconciliation -> command-line summary
```

The command-line program can use one or two worker processes. Workers perform the fixed employee transformation. The coordinator receives the transformed batches and performs the SQLite writes one batch at a time. This differs from the earlier design where workers wrote directly to PostgreSQL; that direct PostgreSQL path is not yet implemented.

![Context view of the migration prototype](assets/context_view.png)

*Figure 3. Earlier prototype context. The implemented Semester I working path uses a command-line entry point and SQLite instead of the web/PostgreSQL boundary.*

## Responsibilities and communication

**Command-line entry point - implemented:** generates the synthetic employee input, chooses one or two workers, optionally injects the selected failure, and prints the final result.

**Batch Splitter - implemented:** divides the input into batches of at most 100 rows.

**Worker processes - implemented:** use Python `ProcessPoolExecutor` to transform separate batches concurrently with the fixed `employee-fixed-v1` mapping.

**Migration Coordinator - implemented:** owns the run, receives transformed batches, writes batches to the destination one at a time, handles the controlled failure/retry, and starts reconciliation.

**SQLite Store - implemented/reused:** persists run metadata, batch state, accepted employee rows, and rejected rows using standard SQLite transactions.

**Reconciler - implemented:** compares expected source IDs with loaded/rejected IDs and reports missing IDs, duplicates, and mapped-value mismatches.

**Web interface / interactive mapping / PostgreSQL / file change tracker - deferred to Semester II:** these remain part of the larger product and are not claimed as implemented Semester I evidence.

## Saved state

The implemented SQLite database saves:

- migration run ID, mapping ID, worker count, and run status,
- batch ID, payload hash, row count, counts, and status,
- committed destination employee rows, and
- rejected source rows with reasons.

Reconciliation is computed after the run and printed rather than stored as its own persistent table. The fixed mapping is represented by the constant mapping ID rather than a separate mapping table in this walking skeleton.

## Persistent ownership and source of truth

Assignment 3 feedback asked which component owns mappings, rejected rows, run status, and batch status, especially after a coordinator restart. The final design makes that boundary explicit:

| State | Semester I source of truth | Owner/writer | Restart consequence | Semester II direction |
|---|---|---|---|---|
| Run identity/status and worker count | SQLite `migration_runs` | Coordinator | Committed run metadata survives, but automatic resume is not implemented. | PostgreSQL stores durable run state and resume/recovery metadata. |
| Batch identity, payload hash, counts and status | SQLite `batches` | Coordinator | A committed `completed` batch can be distinguished from an uncommitted/failed batch. | PostgreSQL keeps the same durable batch identity and later adds a safe claim/lease field for concurrent writers. |
| Destination employee rows | SQLite `employees` | Coordinator transaction | Committed destination rows survive coordinator restart. | PostgreSQL becomes authoritative destination storage. |
| Rejected rows and reasons | SQLite `rejected_records` | Coordinator transaction | Committed rejection records survive coordinator restart. | PostgreSQL stores rejected-record evidence with the run/batch. |
| Mapping identity | `migration_runs.mapping_id` plus the code constant `employee-fixed-v1` | Coordinator/code | The ID survives, but the full mapping definition is not independently persisted, so automatic resume is intentionally unsupported. | Persist the user-approved mapping definition and make it immutable for the run. |
| Source rows / transformed batch payload | Memory during the current CLI run | CLI / workers | These are not durable enough to resume an unexpected process crash automatically. | Persist a source-file reference/hash and enough batch metadata to reconstruct pending work safely. |
| Final reconciliation totals | Computed from source rows plus SQLite contents | Reconciler | Not stored as an authoritative report in Semester I. | Persist a final reconciliation/report record after verification. |

Therefore, **SQLite is the Semester I source of truth for committed run, batch, destination, and rejection state**. The coordinator is not itself the durable authority. However, because source input and the complete mapping definition are not persisted, the current prototype deliberately does not claim crash-resume support. A restart can inspect committed state, but Semester II must add the missing durable inputs before automatic continuation is safe.

## Where parts run

The command-line coordinator and one or two worker processes run on one computer. SQLite is a local file on that computer. The benchmark therefore measures this local walking skeleton only; it is not evidence of production multi-machine behavior.

## Final build, reuse, simulation, and deferred status

| Status | Final Semester I item |
|---|---|
| Built | batching, fixed transformation, worker-process execution, coordinator persistence, reconciliation, failure injection, benchmark command |
| Reused | Python standard library, `concurrent.futures`, `sqlite3`, hashing/CSV utilities, GitHub Actions runner configuration |
| Simulated | worker/database-style failure after row 37 and before commit |
| Deferred to Semester II | PostgreSQL path, concurrent destination writes, interactive mapping, web monitoring |
| Deferred to Semester II | file-based change tracking, extra input formats, production authentication, multi-machine deployment |
| Verified | hosted GitHub Actions check passed both automated tests on December 7, 2026 |

# 5 Component design and interfaces

## Component responsibility table

| Component | Semester I implementation responsibility | Input | Output or state change |
|---|---|---|---|
| CLI / test driver | Start normal, adverse, or benchmark run | row count, worker count, optional failure point | console result and evidence files |
| Batch Splitter | Divide validated rows | source rows | batches of 1 to 100 rows |
| Worker process | Transform one batch | source rows and fixed mapping | accepted and rejected transformed rows |
| Coordinator | Schedule workers, persist transformed batches, retry selected failure, reconcile | transformed batches and run settings | batch state, destination rows, final summary |
| SQLite Store | Persist current walking-skeleton state | coordinator transaction | committed rows or rollback |
| Reconciler | Compare expected and observed IDs/values | source rows plus SQLite contents | loaded, rejected, missing, duplicate, mismatch counts |

## Critical operation - PROCESS_BATCH

The logical critical operation remains `PROCESS_BATCH`, linked to F3, F4, C1, and C2. In the implemented Semester I path it spans two stages: a worker transforms the batch, and the coordinator persists the transformed result.

### Input

```text
run_id: string
batch_id: string
source_rows: 1 to 100 employee rows
mapping_id: employee-fixed-v1
payload_hash: SHA-256 of normalized source rows
```

### Output

The batch-level interface uses one consistent count-based response shape. It does **not** return `loaded_ids` or the full rejected-row list in the success response. Those details remain in persistent tables and are used by reconciliation.

Successful first completion:

```text
status: completed
batch_id: B0004
loaded_count: 100
rejected_count: 0
reused_saved_result: false
```

Successful repeat after the batch was already committed, such as when the completion reply was lost:

```text
status: completed
batch_id: B0004
loaded_count: 100
rejected_count: 0
reused_saved_result: true
```

Conflicting reuse of the same batch ID with different contents:

```text
status: batch_identity_conflict
batch_id: B0004
```

A pre-commit failure does not return a completed response. The transaction rolls back, the batch is recorded as `failed`, and the coordinator may retry the same batch.

The run-level CLI output separately contains elapsed time, throughput, total rows, loaded rows, rejected rows, missing IDs, duplicate IDs, and mapped-value mismatches.

### Implemented state changes

1. Split source rows into stable 100-row batches.
2. Transform batches in one or two worker processes.
3. Coordinator checks whether the batch already exists and whether its payload hash matches.
4. Begin one SQLite transaction for the batch.
5. Insert accepted destination rows and rejected-row records.
6. Mark the batch `completed` with counts.
7. Commit the transaction.
8. Reconcile the complete run.

If the controlled failure occurs before commit, SQLite rolls back the transaction. The coordinator records the batch as failed in a separate recovery update and retries the same batch identity.

### Repeated, lost-reply, and overlapping behavior

Different batches can be transformed by two workers at the same time. Destination persistence is currently serialized by the coordinator, which avoids concurrent SQLite writers in this walking skeleton.

**Committed batch but completion reply lost:** the caller/coordinator retries using the same `run_id`, `batch_id`, and payload. The persistence function looks up the durable `batches` record before inserting. If the saved payload hash matches and the saved status is `completed`, it returns the saved `loaded_count` and `rejected_count` with `reused_saved_result: true`. It does **not** insert the destination rows a second time. If the same batch ID is reused with a different payload hash, it returns `batch_identity_conflict`. This distinguishes “the batch never committed” from “the batch committed but the reply disappeared.”

The lost-reply behavior is present in the current persistence logic, but the recorded Semester I evidence set does not include a separate injected lost-reply test. The dedicated overlap/lost-reply test remains an explicit verification item before concurrent destination writers are enabled.

The earlier design proposed an explicit persistent in-progress batch claim for concurrent writers. That specific mechanism is **not yet implemented or tested**, because the current coordinator performs destination writes serially.

# 6 Data structure design

The implemented SQLite schema is smaller than the complete Semester II data model.

| Record/table | Fields used in the walking skeleton | Rule |
|---|---|---|
| `migration_runs` | `run_id`, `mapping_id`, `worker_count`, `status` | one row per run |
| `batches` | `run_id`, `batch_id`, `payload_hash`, `row_count`, `loaded_count`, `rejected_count`, `status` | `(run_id, batch_id)` is unique |
| `employees` | `run_id`, `employee_id`, `first_name`, `last_name`, `start_date`, `batch_id` | `(run_id, employee_id)` is unique |
| `rejected_records` | `run_id`, `source_id`, `batch_id`, `reason` | `(run_id, source_id)` is unique |

The fixed mapping is identified as `employee-fixed-v1` and is not stored as a separate mapping record yet. Reconciliation totals are computed from the source plus the persisted employee/rejection records instead of being stored in a dedicated report table.

The main implemented correctness rules are:

- a destination employee ID cannot be inserted twice within one run,
- a rejected source ID cannot be inserted twice within one run,
- a successful batch transaction commits its destination rows, rejection rows, and completed batch state together,
- a pre-commit failure leaves none of those batch writes final, and
- final reconciliation must report every source ID as loaded or rejected, with zero missing and zero duplicates for the observed normal/adverse runs.

# 7 Algorithm design and execution

## Implemented algorithm

```text
RUN_MIGRATION(source_rows, worker_count):
    split source_rows into batches of at most 100

    in worker process pool:
        transform each batch into accepted_rows and rejected_rows

    for each transformed batch at the coordinator:
        look up saved batch identity and payload hash
        if same batch is already completed with the same hash:
            return saved counts; do not insert again
        if same batch ID has a different hash:
            return batch_identity_conflict

        begin SQLite transaction
        insert accepted_rows
        insert rejected_rows
        mark batch completed with loaded/rejected counts
        commit

        if selected failure occurs before commit:
            rollback
            record batch failed
            retry the same transformed batch once

    reconcile expected source IDs with loaded/rejected IDs
    print final counts and timing
```

All transformed batches are collected from the process pool before the coordinator begins destination writes. This algorithm allows worker transformation to overlap while keeping destination writes serialized. That implementation choice is simpler and reliable for the SQLite walking skeleton, but it may reduce the performance benefit of two workers.

## Normal and interrupted sequences

![Normal and interrupted PROCESS_BATCH sequences](assets/batch_sequence.png)

*Figure 4. Design target for normal and interrupted batch transactions. The implemented Semester I prototype preserves the rollback/retry behavior, but the coordinator performs the SQLite transaction after the worker transforms the batch.*

**Normal observed path:** ten 100-row batches were transformed and committed. Reconciliation reported 1,000 loaded, 0 rejected, 0 missing, 0 duplicate, and 0 mismatch.

**Interrupted observed path:** B0004 failed after its 37th destination insert and before commit. SQLite rollback left 0 final B0004 rows. The same B0004 was retried, committed successfully, and the final 1,000-row run again had 0 missing, 0 duplicate, and 0 mismatch.

# 8 Failures and security

## Adverse scenarios

| Scenario | Final Semester I status | Caller-visible or saved outcome | Recovery |
|---|---|---|---|
| Failure after row 37 before commit | **Observed** | B0004 transaction rolled back; 0 B0004 rows remained; batch recorded failed before retry | retry same B0004 without resetting the database |
| Batch commits but completion reply is lost | **Specified and supported by current persistence logic; not separately injected in recorded evidence** | SQLite `batches` record is already `completed` with the same payload hash and saved counts | retry the same batch identity; return the saved count response with `reused_saved_result: true`; do not insert again |
| Same completed batch repeated normally | Implemented logic, not separately reported as final observed evidence | saved completed result is returned for the same payload hash | no second insert |
| SQLite/database unavailable | **Deferred / not exercised** | batch must not be reported completed | preserve prior committed state and retry only after store access is restored; automatic crash resume is not implemented |

## Misuse cases

The CSV-reading helper checks source headers and duplicate IDs, but CSV import is not exposed by the current CLI, which generates synthetic input. A repeated batch ID with different contents produces `batch_identity_conflict` in the persistence function. Neither misuse case was separately exercised in the recorded final tests.

## Selected adverse case

The selected final adverse test is the controlled B0004 failure after row 37. The setup, observed result, and raw output are saved in [T3 test evidence](evidence/tests.md#t3--failure-and-retry).

This test establishes one chosen failure boundary only. It does not establish recovery from process death, permanent database loss, a real PostgreSQL outage, or every possible ordering of concurrent work.

# 9 Implementation and feasibility

## Working end-to-end path

The final Semester I prototype is implemented in [`src/migration_app.py`](src/migration_app.py). It performs a meaningful F3/F4/C1/C2 path from synthetic input through transformation, transactional persistence, retry behavior, reconciliation, and a caller-visible command-line result.

The normal command is:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db normal.db
```

The selected adverse command is:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db adverse.db --fail-batch B0004 --fail-after 37
```

Full prerequisites, commands, expected outcomes, reset behavior, and recovery instructions are in [`README.md`](README.md). The executable experiment/prototype script requested in the Assignment 3 feedback is [`src/migration_app.py`](src/migration_app.py); it is present in the current submission rather than only described in the design.

## Earlier feasibility result

The Assignment 3 SQLite experiment used one 100-row batch, failed after row 37 before commit, and observed zero rows after rollback and 100 after retry, with no missing, duplicate, or incorrectly mapped IDs. The Semester I final prototype extends that earlier transaction check to a ten-batch working path with worker processes and reconciliation. The recorded evidence is in Section 10.

## Final Semester I implementation status

| Status | Item |
|---|---|
| Implemented and observed | 1,000-row normal path, two worker-process transformation, SQLite batch transactions, reconciliation |
| Implemented and observed | B0004 row-37 rollback and retry |
| Implemented and observed | one-worker versus two-worker 100,000-row benchmark command |
| Reused | Python standard library, `ProcessPoolExecutor`, SQLite, GitHub Actions configuration |
| Simulated | selected pre-commit failure after row 37 |
| Deferred to Semester II | PostgreSQL, persistent concurrent batch-claim protocol, web upload/mapping, richer monitoring UI |
| Deferred | file-based change tracking, extra formats, production authentication, multi-machine deployment |
| Verified CI | GitHub Actions passed both automated tests; revision and output recorded in [CI evidence](evidence/ci.md) |

## Automated check and CI

The repository contains [`tests/test_migration.py`](tests/test_migration.py) and [`.github/workflows/ibsan-migration-ci.yml`](../.github/workflows/ibsan-migration-ci.yml). The workflow runs from the `Ibsan_Hossain` project directory:

```text
python -m unittest discover -s tests -v
```

The hosted workflow **Ibsan migration-ci** passed on December 7, 2026, for commit `413234748f106ec7952e8ab38c6516e744aaf18c` on `main`. Both `test_normal_end_to_end` and `test_failure_after_row_37_rolls_back_then_retries` passed with `Ran 2 tests in 0.486s` and `OK`. The check ran on GitHub Actions with Python 3.13. [Recorded CI output](evidence/ci.md) · [Successful hosted run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/47931704578). The check covers the current SQLite prototype, not the planned PostgreSQL system.

The implementation code used by the recorded normal test, adverse test, benchmark, and CI evidence was not changed for Assignment 6. Assignment 6 reconciles the final documentation and continuation plan, so the recorded evidence remains tied to the same tested code revision rather than being presented as a new implementation result.

# 10 Testing and verification

## T1 - normal end-to-end path

**Requirement:** F3, F4, C1.

**Setup:** fresh SQLite destination; 1,000 generated valid employee rows; ten 100-row batches; fixed mapping; two worker processes.

**Expected:** 1,000 loaded, 0 rejected, 0 missing, 0 duplicate, 0 mapped-value mismatch.

**Actual observation:** the run completed with exactly 1,000 loaded, 0 rejected, 0 missing, 0 duplicate, and 0 mismatch. The observed elapsed time in this run was 0.999449 seconds (1,000.55 records/s). This single timing is evidence for the run, not a general performance claim.

**Code revision identity:** `src/migration_app.py` SHA-256 `011326c9cb95dcd15744e60f300cf89d6aa8483635d0e4366864d7261387f0fb`.

**Raw evidence:** [T1 test evidence](evidence/tests.md#t1--normal-migration).

## T3 - selected adverse test: failure before commit

**Requirement:** C2.

**Setup:** same code revision as T1, the same 1,000-row workload, two workers, and an injected failure in B0004 after 37 destination inserts and before commit.

**Expected:** 0 B0004 rows remain after rollback; retry the same batch; final run has all 1,000 IDs accounted for once.

**Actual observation:** after the injected failure, `rows_after_rollback` was 0. The retry completed and the final run reported 1,000 loaded, 0 missing, 0 duplicate, and 0 mismatch. The observed run elapsed time was 0.966639 seconds.

**Recovery plan demonstrated:** retry the same B0004 identity without resetting accepted state from the other batches.

**Raw evidence:** [T3 test evidence](evidence/tests.md#t3--failure-and-retry).

## Unsupported or deferred tests

The earlier T2 concurrent same-batch claim test remains deferred because the current SQLite implementation serializes destination persistence at the coordinator instead of allowing concurrent writers. A dedicated **committed-but-reply-lost** test is also still planned: commit B0004, suppress or discard the completion response, repeat the same batch identity and payload, and verify that the saved completed counts are returned with no second insert. The current persistence logic supports that lookup/reuse path, but it is not presented as recorded Semester I test evidence. T4 invalid-row behavior is implemented by the transformation rule but was not selected as one of the recorded final observed tests.

## Actual benchmark and baseline

The meaningful baseline is **one worker**. The candidate is **two workers** using the same code, same 100,000 generated source rows, same fixed mapping, same 100-row batch size, and a fresh SQLite database for every trial. Five runs were recorded for each worker count. The timer starts immediately before the process pool begins transforming batches and stops after reconciliation, excluding input generation, initial database setup, and the final run-status update. Throughput is the number of source rows divided by elapsed seconds.

| Mode | Throughput runs (records/s) | Median |
|---|---|---:|
| 1 worker | 29,887.81; 34,986.34; 33,438.24; 35,238.64; 31,925.37 | **33,438.24 records/s** |
| 2 workers | 34,372.88; 32,428.09; 30,072.43; 32,601.45; 33,641.34 | **32,601.45 records/s** |

**Observed result:** two workers were **2.50% slower** at the median than one worker. The earlier proposed target of at least 25% higher throughput was **not met**.

This negative result is useful. In the current skeleton, the employee transformation is simple and SQLite destination writes are serialized by the coordinator. Process startup and inter-process communication may explain the observed overhead, but their individual costs were not measured. The result does not show that two workers are universally slower; it shows that this particular walking skeleton did not justify the added worker count under the recorded workload/environment.

Every benchmark run still reported 100,000 loaded, 0 rejected, 0 missing, 0 duplicate, and 0 mismatch.

**Raw evidence and environment:** [`evidence/benchmark.csv`](evidence/benchmark.csv) and [`evidence/benchmark.md`](evidence/benchmark.md).

**Recorded benchmark environment:** python=3.13.5; implementation=CPython; os=Linux 6.18.64; machine=x86_64; cpu_count=5; sqlite=3.46.1.

## Final requirement-to-evidence traceability

| Requirement | Final Semester I status | Evidence or limitation | Semester II work needed |
|---|---|---|---|
| F1 - CSV upload and validation | **Deferred** | `read_csv` contains header/duplicate checks, but the CLI generates input and does not expose file upload. | Add web/CLI file selection, run malformed/unsupported-input tests, and preserve the accepted source file identity for the run. |
| F2 - interactive field mapping | **Deferred** | The prototype uses fixed mapping ID `employee-fixed-v1`. | Add a user-approved mapping interface and persist an immutable mapping record for each run. |
| F3 - batch processing and transformation | **Implemented and observed** | T1 and T3 use 100-row batches and one/two worker-process transformation. | Repeat after PostgreSQL integration and later with concurrent destination loading. |
| F4 - monitoring and final summary | **Partially implemented and observed** | CLI prints batch outcomes and final loaded/rejected/missing/duplicate/mismatch counts; no browser monitoring UI exists. | Add persistent progress/error events and a web status/report view. |
| F5 - file-based change detection | **Deferred** | No change-tracking implementation is claimed. | Compare source keys plus a stable record hash/version between file revisions and test unchanged/changed/new records. |
| C1 - correct mapping and exactly-once accounting | **Implemented and observed for the SQLite prototype** | T1/T3 finish with zero missing, duplicate, and mismatch counts; destination IDs are unique per run. | Re-run the same checks with persisted user mapping and PostgreSQL. |
| C2 - pre-commit rollback and duplicate-free retry | **Implemented and observed for the SQLite prototype** | T3 fails B0004 after row 37, observes zero final B0004 rows, retries, and finishes with zero duplicates. The persistence logic also reuses a saved completed result when the same batch/hash is repeated after commit. | Reproduce the same transaction boundary in PostgreSQL and add both the deferred concurrent same-batch test and a dedicated committed-but-reply-lost test. |
| Q1 - two-worker throughput target | **Measured; target not met** | Five 100,000-row trials per mode gave 33,438.24 records/s median for one worker and 32,601.45 for two workers. | Profile the bottleneck, move to PostgreSQL/representative work, then repeat the controlled baseline comparison before claiming a speed benefit. |

# 11 Operation maintenance and future work

## Startup and normal run

From the `Ibsan_Hossain` project directory, use Python 3.13. The prototype uses only the Python standard library. Run the automated tests first:

```bash
python -m unittest discover -s tests -v
```

Both tests should pass. Then run the normal path:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db normal.db
```

A healthy run ends with `loaded: 1000`, `rejected: 0`, `missing: 0`, `duplicate: 0`, and `mismatch: 0`. The command also reports elapsed time and throughput. Full reproduction instructions are in [`README.md`](README.md).

## Diagnosis

If the prototype does not produce the expected result, diagnose it in this order:

1. **Confirm the environment.** Run from the `Ibsan_Hossain` directory with Python 3.13 and no third-party dependencies.
2. **Run the automated tests.** A failing normal test indicates that the end-to-end path or reconciliation changed. A failing adverse test indicates that the rollback/retry boundary changed.
3. **Read the final reconciliation counts.** Any nonzero `missing`, `duplicate`, or `mismatch` count is a correctness failure, not only a performance problem. Preserve the console output and database file before changing code.
4. **Check the adverse observation.** The selected failure test must report `rows_after_rollback: 0`. A nonzero value means the batch transaction boundary is no longer satisfying C2.
5. **Treat throughput separately from correctness.** A slower two-worker result does not make a correct run incorrect. Compare performance only with the same row count, batch size, transformation, worker counts, reset procedure, and machine environment.

The SQLite tables `migration_runs`, `batches`, `employees`, and `rejected_records` contain the saved state needed to inspect which run and batch reached a final state. The current prototype does not include a separate diagnostic UI.

## Recovery

For the supported B0004 failure, run the adverse command from `README.md`. The failure occurs after 37 inserts but before commit. SQLite rolls the transaction back, the program verifies that zero B0004 destination rows remain, records the failed batch state separately, and retries the same batch identity without deleting already committed batches.

If a batch **already committed but its completion reply is lost**, do not assume it failed and do not create a new batch ID. Retry the same `run_id`, `batch_id`, and payload. The coordinator checks the persistent `batches` record and payload hash first. A saved `completed` record returns the stored counts with `reused_saved_result: true`; the destination rows are not inserted again. This is the designed recovery rule for the Assignment 3 lost-reply case.

If SQLite becomes unavailable or the Python process terminates unexpectedly, automatic resume is **not implemented**. Preserve the database and console output for diagnosis. After restoring access, start a new independent run with a fresh database path and verify reconciliation before treating the migration as successful. This is a documented limitation rather than a claim of crash recovery. Semester II should add durable source/mapping information plus persistent run/batch claims so completed, failed, and safe-to-retry work can be distinguished after restart.

## Likely Semester II change and impact analysis

The first major change should be replacing the local SQLite destination with PostgreSQL while preserving the same 100-row transaction boundary.

| Area | Effect of the PostgreSQL change | Required verification |
|---|---|---|
| Components | Replace the SQLite persistence implementation with a PostgreSQL-backed store; the coordinator and worker transformation roles can remain. | Normal and adverse paths still reach the same caller-visible outcomes. |
| Interfaces | `PROCESS_BATCH` can keep the same logical input/output, but database connection/configuration and error handling must be added. | Database failures are surfaced as failed work, never as completed batches. |
| Data | Recreate `migration_runs`, `batches`, `employees`, and `rejected_records` with the same uniqueness and foreign-key intent. | Unique IDs and batch identities prevent duplicate final rows under retries. |
| Algorithm | Keep transformation separate from the transaction. PostgreSQL can later support concurrent destination writers, but that must not be enabled until batch claiming is safe. Preserve the “lookup completed batch before insert” rule for lost replies. | Re-run T1/T3 first; then implement and run the deferred T2 same-batch overlap test and the committed-but-reply-lost test. |
| Tests and benchmark | Existing SQLite evidence remains historical Semester I evidence, not PostgreSQL evidence. | Re-run normal/adverse tests and the one-worker/two-worker benchmark under the new environment with units and configuration recorded. |

A second later change will replace `employee-fixed-v1` with a user-approved mapping. That mapping must be persisted and immutable for one run so a retry cannot apply different transformation rules to the same batch.

## Semester II continuation milestones

| Milestone | Depends on | Completion criteria |
|---|---|---|
| M1 - PostgreSQL parity | Semester I schema, C1/C2 transaction rules, current tests | PostgreSQL version passes the normal 1,000-row test and B0004 rollback/retry with zero missing, duplicate, or mismatch counts. |
| M2 - real CSV upload and saved mapping | M1 and the existing CSV/mapping model | User can provide a CSV, see its fields, define the required employee mapping, save that mapping for the run, and receive a clear error for malformed/missing required fields. |
| M3 - safe concurrent loading and performance evaluation | M1; persistent batch identity/claim design | Two destination workers cannot commit the same batch twice; the deferred overlap test and committed-but-reply-lost test pass; one-worker and two-worker benchmarks are repeated under identical conditions and reported whether positive or negative. |
| M4 - web progress, errors, and reconciliation report | M1-M3 run/batch states | User can see run progress, failed/rejected work, and a final report whose totals agree with database reconciliation. |
| M5 - limited file-based change tracking | M2 stable source keys and saved mapping | Given an original and newer source file, the system identifies unchanged, changed, and new records; only changed/new records are selected for later processing in the defined test. |

The milestones are intentionally ordered so the web interface does not hide an unverified storage/retry path and performance work does not proceed without correctness checks.

## Major risks and responsible-design considerations

| Risk or responsibility | Why it matters | Response |
|---|---|---|
| Silent data corruption or incorrect mapping | A fast migration is not useful if records are missing, duplicated, or transformed incorrectly. | Keep reconciliation, unique IDs, immutable per-run mapping, explicit rejection reasons, and C1/C2 tests as release gates. |
| Sensitive source data | Real migration data may contain personal or justice-related information. | Continue development with synthetic data; do not log unnecessary source contents; add authentication/access controls before any real-data use; do not claim the classroom prototype is approved for production records. |
| Unsafe retry/concurrency behavior | Multiple workers, retries, or lost replies can create duplicates or inconsistent state if ownership is unclear. | Use persistent batch identity/hash, database uniqueness, and saved completed results; implement both the T2 overlap test and committed-but-reply-lost test before enabling concurrent destination writers. |
| Misleading performance claims | The Semester I two-worker benchmark was slower, and a local machine is not a production distributed system. | Preserve negative results, record units/environment, compare identical workloads, and make no speed or scale claim until new measurements support it. |
| Scope growth | Web UI, PostgreSQL, monitoring, concurrency, and change tracking can exceed one semester if built at once. | Follow M1-M5 dependencies and require each completion criterion before expanding to the next dependent capability. |

## Final Semester I limitations

The completed Semester I prototype supports a reproducible local correctness path, not the complete product. PostgreSQL, interactive web mapping, concurrent destination loading, crash resume, richer monitoring, file-based change tracking, production authentication, and multi-machine deployment remain unsupported or deferred. The benchmark also does not establish a performance advantage for two workers. These limits are intentionally preserved so Semester II starts from evidence rather than assumptions.

# 12 Revision history and references

## Revision history

| Revision date | Change to my design | Reason and evidence |
|---|---|---|
| November 6, 2026 | Created the initial Assignment 1 problem, workflow, bounded contribution, and Semester II web-based migration goal. | Assignment 1 problem framing. |
| November 13, 2026 | Added requirements, correctness rules, performance target, and alternative comparison. | Assignment 2. |
| November 22, 2026 | Selected the custom multi-worker approach, defined 100-row batches, architecture, interface, and feasibility spike. | Assignment 3. |
| November 30, 2026 | Added records, pseudocode, normal/interrupted traces, failure/misuse cases, planned tests, and measurement method. | Assignment 4. |
| December 6-7, 2026 | Implemented the CLI working path, normal/adverse tests, benchmark and README. Reconciled Sections 4-8 with SQLite/coordinator persistence, recorded the unmet throughput target, and verified the hosted GitHub Actions run. | Assignment 5; [test evidence](evidence/tests.md), [benchmark](evidence/benchmark.md), [CI evidence](evidence/ci.md). |
| December 11-15, 2026 | Reconciled the final twelve-section design, incorporated the previously received Assignment 3 grading feedback, added final requirement-to-evidence status, diagnosis and recovery procedures, PostgreSQL change-impact analysis, Semester II milestones/dependencies/completion criteria, and responsible-design risks. Corrected comparison fairness, persistent state ownership, response shape, lost-reply recovery, and repository continuity without changing the tested implementation. | Assignment 6 final package; recorded Assignment 5 implementation evidence remains tied to the unchanged code revision. |

## Feedback incorporated

The table below records the instructor feedback that materially changed the design. The Assignment 3 source/date is stated explicitly as requested in that grading feedback.

| Source / date | Feedback item | Section(s) changed | Final response | Status |
|---|---|---|---|---|
| Earlier instructor direction, Assignments 1-2 | Generalize beyond justice records. | Sections 1, 3, 4 | Kept the published justice opportunity as motivation but designed a general migration product and used synthetic employee data. | Resolved for design. |
| Earlier instructor direction, Assignments 1-2 | Narrow the first working path and tie distributed work to a specific migration stage. | Sections 1, 2, 4, 7, 9 | Limited Semester I to batch transformation/loading/reconciliation with fixed mapping, 1,000 rows, 100-row batches and local workers. | Resolved for Semester I boundary. |
| **Instructor — Assignment 3 grading feedback, received after the Nov. 22, 2026 Assignment 3 submission** | Compare the custom system, baseline and Spark using the same standard; do not treat application features as built in only for the custom option. | **Section 3** | Rewrote the alternatives so all three require the same surrounding upload/mapping/monitoring/reconciliation/change-tracking application work; only their processing approach differs. | **Resolved.** |
| Instructor — Assignment 3 grading feedback, received after Nov. 22, 2026 submission | Identify who owns mappings, rejected rows, run status and batch status, and name the source of truth after coordinator restart. | **Sections 4 and 6; Section 11 recovery** | Added the persistent-ownership/source-of-truth table. SQLite is authoritative for committed run, batch, destination and rejection state; mapping identity is stored, while the full mapping/source payload is not durable enough for automatic crash resume. Semester II PostgreSQL responsibilities are explicit. | **Resolved for design; crash resume remains intentionally deferred.** |
| Instructor — Assignment 3 grading feedback, received after Nov. 22, 2026 submission | Make the declared success response match the example. | **Section 5** | Standardized on a count-based batch response: `status`, `batch_id`, `loaded_count`, `rejected_count`, and `reused_saved_result` for completed results. No success response claims to return full ID/rejection lists. | **Resolved.** |
| Instructor — Assignment 3 grading feedback, received after Nov. 22, 2026 submission | Define what happens when a batch commits successfully but its completion reply is lost. | **Sections 5, 7, 8, 10** | The caller retries the same run/batch identity and payload. The durable completed batch record and payload hash distinguish this case from rollback; the saved counts are returned with `reused_saved_result: true` and no second insert. | **Specified and supported by current persistence logic; dedicated injected lost-reply evidence remains open for Semester II verification.** |
| Instructor — Assignment 3 grading feedback, received after Nov. 22, 2026 submission | For every feedback item, include source/date, section changed and resolution status. | **Section 12** | Replaced the generic feedback table with this source/date/section/status table. | **Resolved.** |
| Instructor — Assignment 3 grading feedback, received after Nov. 22, 2026 submission | Retire competing earlier design drafts so there is one current design. | Repository organization / README / Section 12 | The current `Ibsan_Hossain` folder uses `DESIGN.md` as the single current design. The two superseded draft filenames named in the feedback are no longer present. The candidate background and problem-understanding paper remain as distinct supporting documents, not competing designs. | **Resolved.** |
| Instructor — Assignment 3 grading feedback, received after Nov. 22, 2026 submission | Restore the experiment script so readers can repeat the feasibility check. | **Section 9 and README** | The executable prototype/experiment is `src/migration_app.py`, with exact normal, adverse, test and benchmark commands in the README. | **Resolved.** |
| Earlier instructor direction, Assignments 2-3 | Define the C2 failure unit and fix the worker-count/repeat method for Q1. | Sections 2, 3, 6, 10 | Uses a batch of at most 100 rows as the transaction/failure unit; benchmark records five one-worker and five two-worker trials with the same workload. | Resolved; the 25% performance target was not met and remains honestly reported. |
| Earlier instructor direction | Defer file-based change tracking until the core path works and maintain one evolving DESIGN.md. | Sections 1, 4, 11, 12 | F5 remains a Semester II milestone; the same `DESIGN.md` is updated rather than creating a new competing design file. | Resolved as a planning/continuity decision. |

**Final feedback status:** The Assignment 3 grading feedback above is now incorporated. No new instructor or peer feedback was received after Assignment 5, so Assignment 6 does not invent additional feedback. The only intentionally open Assignment 3 item is a dedicated injected test of the committed-but-reply-lost scenario; the recovery rule and current lookup/reuse behavior are specified, but that scenario is not mislabeled as recorded Semester I evidence.

## Open questions

| Open question | Why it matters | Next action |
|---|---|---|
| Will PostgreSQL change the rollback/retry behavior observed with SQLite? | PostgreSQL is the planned Semester II destination. | implement the same 100-row transaction and rerun T1/T3 |
| Can two workers become beneficial with a more representative storage/transform workload? | the current measured median was 2.50% slower with two workers | profile the current path, then repeat under PostgreSQL and/or a heavier justified transformation |
| Does the persistent batch-claim design prevent same-batch overlap and lost-reply retries from duplicating work with concurrent writers? | current coordinator serialization avoids the race, and lost-reply behavior is not separately injected in recorded evidence | implement and run the T2 overlap test plus the committed-but-reply-lost test |

## Assistance and reuse

The working skeleton uses only Python standard-library components and synthetic data. The implementation, tests, evidence files, README instructions, and CI workflow are stored in the repository. Observed SQLite evidence is kept separate from planned PostgreSQL behavior. ChatGPT assisted with drafting the design, generating and checking the prototype and tests, and organizing the evidence.

## References

1. Los Angeles County Sheriff's Department. *Integrated Justice Information System - Exhibit A: Statement of Work, RFP 712-SH.* Supports migration mapping, transformation, validation, reconciliation, and full/incremental migration requirements.

   https://lasd.org/wp-content/uploads/2026/10/Solicitations_RFP712-SH_4_ExhA_100126.pdf

2. Apache Spark. *Cluster Mode Overview.* Reference for dividing larger work into tasks and worker processes.

   https://spark.apache.org/docs/latest/cluster-overview.html

3. PostgreSQL Global Development Group. *Transactions.* Reference for the planned PostgreSQL transaction boundary.

   https://www.postgresql.org/docs/current/tutorial-transactions.html

4. Python Software Foundation. *concurrent.futures - Launching parallel tasks.* Used for the local worker-process model.

   https://docs.python.org/3/library/concurrent.futures.html

5. CSC 59866 course materials. *Software Project Design Handbook* and *Design Document Template*, Fall 2026. Used for the Assignment 5 working-path evidence and the Assignment 6 final reconciliation, reproducibility, maintenance, and continuation requirements.
