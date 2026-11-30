# Distributed Data Migration System Design

**Author:** Ibsan Hossain  
**Course:** CSC 59866  
**Selected project and option:** B2 - Reliable Data Exchange for Integrated Justice Records; generalized as a data-migration system  
**Current assignment:** 4  
**Assignment 4 presentation:** November 30, 2026, 6:30 p.m.  
**Last updated:** November 30, 2026  
**Document status:** Assignment 4 draft - ready for review

# Progress note

For Assignment 4, I connected the core migration requirements to concrete data records, algorithms, failure behavior, and planned tests. I defined persistent records for migration runs, mappings, batches, accepted destination rows, rejected rows, and reconciliation results. I refined `PROCESS_BATCH` so a batch has a stable identity, only one worker can actively claim it, and accepted/rejected results commit together. I added normal, interrupted, and overlapping execution sequences, including retry after a failure before commit. I also defined four planned tests covering normal processing, overlapping work, rollback/retry behavior, and invalid-row handling, plus the one-worker baseline for the Q1 throughput comparison. The earlier SQLite feasibility spike remains limited evidence; PostgreSQL and the complete one-worker/two-worker path are still planned.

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

## Six-week contribution

During this six-week design period, I will define the bounded core migration capability that the Semester II system will implement. The focus is the path from structured source data to a mapped destination schema, followed by dividing the migration into smaller units of work that can be assigned to multiple workers and loaded into a destination database.

The design also keeps the larger product requirements visible: a web interface for upload and mapping, progress and error monitoring, and limited file-based change detection.

The bounded first working path is smaller: 1,000 synthetic CSV rows, one fixed mapping, 100-row batches, exactly two workers, destination loading, and reconciliation. This smaller path is intended to prove the core processing and correctness behavior before the surrounding web and change-tracking features are connected.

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
| F4 | The user must be able to monitor migration status and errors and view a final summary containing total, completed, rejected/failed, missing, and duplicate results. | Run a controlled migration and confirm that progress/error information changes during processing and that the final totals match the actual results. | Sections 4-7; T1-T3 |
| F5 | When a newer version of previously migrated source data is provided, the completed system should identify new or changed records so unchanged records do not need to be processed again. | Use an original file and a second version containing an unchanged record, a changed record, and a new record. Confirm that the changed and new records are identified for later processing. | Later Semester II |
| C1 | Every record reported as successfully migrated must match the approved field mapping and transformation rules and must be accounted for exactly once. | Compare the source IDs, rejected IDs, and destination records with known expected results. | Sections 6-7; T1-T2 |
| C2 | One initial migration failure unit is one batch of at most 100 rows. If a worker or database failure occurs before commit, zero destination rows from that batch are committed. A successful retry must not create duplicate IDs. | Simulate a failure after writing row 37 of a 100-row batch but before commit. Confirm that 0 rows remain after rollback. Retry the complete batch and confirm all expected IDs appear once. | Sections 7-10; T3 |
| Q1 | **Proposed target:** On the same computer, the same 100,000-row synthetic CSV and transformations will be run five times with one worker and five times with exactly two workers. After resetting the destination between runs, the median two-worker throughput should be at least 25% higher in records per second while still satisfying C1 and C2. | Record elapsed time and throughput for every run. Compare the median one-worker and two-worker results and perform reconciliation after each run. | Section 10; planned |

## First-prototype requirement subset

The first core prototype concentrates on the part of the requirements needed to test the distributed migration path:

- CSV input with known required fields,
- one fixed employee mapping instead of interactive web mapping,
- 100-row batches,
- exactly two workers,
- PostgreSQL as the planned destination,
- row rejection,
- batch rollback/retry behavior,
- progress/error information at the coordinator level, and
- reconciliation for loaded, rejected, missing, and duplicate IDs.

The web upload/mapping interface and F5 change tracking are added after this core path works.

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

The alternatives are compared against the same overall migration product. The distributed-processing choice does not remove the web interface, mapping, monitoring, or later file-based change-tracking requirements.

| Approach | Useful behavior | Main limitation |
|---|---|---|
| Single-worker ETL baseline | One worker can read, transform, load, and reconcile records in order. It is simpler and provides a baseline for Q1. The same web mapping and monitoring layer could still be placed around it. | All processing is sequential and may become slow for larger datasets. Change tracking and monitoring still require application logic. |
| Custom multi-worker migration system | The migration can be divided into smaller jobs processed by multiple workers. The same focused application can contain the web UI, field mapping, progress/error monitoring, reconciliation, and later file-based change tracking. | The design must explicitly handle batch assignment, failures, retries, duplicate work, coordination, and job size. |
| Apache Spark | Spark already supports parallel processing of structured data and could handle the large-data processing portion. | Spark is a general-purpose processing framework rather than the complete migration product. The web mapping interface, user-facing progress/error reporting, destination rules, reconciliation, and file-based change tracking still require separate application logic. |

## Comparison against the same requirements

| Requirement area | Single-worker baseline | Custom multi-worker system | Apache Spark |
|---|---|---|---|
| F1-F2: web input and field mapping | Can support through application logic. | Built into the same migration application. | Requires a separate application layer around Spark. |
| F3: processing | Sequential. | Divides batches among workers. | Strong parallel-processing support. |
| F4: progress/error monitoring | Must be added. | Can be designed directly into the migration system. | User-facing monitoring still requires separate application logic. |
| F5: file-based change detection | Must be added. | Can be included in the same file-based workflow. | Must be added separately for uploaded files. |
| C1-C2: correctness and failure behavior | Simpler to coordinate. | Requires explicit batch coordination and retry rules. | Migration-specific destination rules still need to be designed. |
| Q1: throughput improvement | Baseline only. | Intended to improve throughput and will be measured. | Designed for parallel processing but may add unnecessary complexity for this project. |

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

The architecture is described at two levels:

1. the **target Semester II product**, which includes the web UI, mapping, monitoring, and change tracking, and
2. the **first core prototype**, which temporarily uses a fixed mapping so the distributed processing and correctness behavior can be tested first.

## Architecture view - target Semester II product

![Target Semester II system architecture](assets/architecture_view.png)

*Figure 2. Target Semester II system architecture.*

## Context view - first core prototype

![Context view of the migration prototype](assets/context_view.png)

*Figure 3. First core prototype context view.*

## Responsibilities and communication

**Web Interface - target product:**  
Lets the user upload the source file, view fields, define the source-to-destination mapping, start the migration, and view progress, errors, and the final result.

**Schema Mapping and Validation - target product:**  
Checks that required destination fields have valid source mappings and stores the approved mapping for the run. The first prototype temporarily replaces this interactive step with one fixed employee mapping.

**CSV Loader:**  
Reads the CSV and identifies source rows and required fields.

**Migration Coordinator:**  
Starts the migration, selects one-worker or two-worker mode for experiments, creates or requests batches, assigns work, receives batch results, tracks run state, and sends status/error information to the monitoring layer.

**Batch Splitter:**  
Divides the input into batches containing no more than 100 rows in the first implementation.

**Worker 1 and Worker 2:**  
Receive batch tasks, perform the approved transformations, identify rejected rows, and attempt destination writes.

**PostgreSQL:**  
Stores committed destination records and acts as the authoritative destination store.

**Monitoring and Error Reporting:**  
Tracks progress and reports completed batches, rejected records, failed batches, worker errors, database errors, and final totals to the user. In the first prototype, this can begin as coordinator/run-report output before being connected to the web UI.

**Reconciler:**  
Compares source IDs, rejected IDs, and stored destination IDs. It reports missing IDs, duplicate IDs, and mapped-value mismatches.

**File Change Tracker - later Semester II:**  
When a newer source file is uploaded, compares record keys and stored version/hash information so new or changed records can be selected for processing again.

## Communication

The main communication path is:

1. the user uploads a source file through the web interface,
2. the user approves the mapping,
3. the coordinator starts the migration,
4. the batch splitter creates work units,
5. workers receive `BatchTask` messages,
6. workers return `BatchResult` information and write accepted rows to PostgreSQL,
7. monitoring receives progress/error events,
8. reconciliation compares expected and observed records, and
9. the final status is shown to the user.

For the first prototype, steps 1-2 are temporarily replaced with a known CSV and fixed mapping.

## Saved state

The important persistent state includes:

- approved mapping information for a migration run,
- committed destination records,
- source record IDs,
- run and batch status,
- rejected records and reasons,
- error information needed for the final report, and
- later, record hash/version information used for file-based change tracking.

Detailed schemas and retention rules will be defined in Assignment 4.

## Where parts run

For development and the first implementation:

- the web application can run locally,
- the coordinator runs on one computer,
- worker 1 and worker 2 run as separate processes on that computer,
- PostgreSQL runs locally,
- monitoring/reconciliation run locally, and
- the later change-tracking logic can run in the same application.

This setup demonstrates separate worker processes and overlapping work. It does not claim production multi-machine fault tolerance.

## What I build, reuse, or simulate

**Build:**

- web upload and mapping workflow,
- CSV validation,
- mapping validation,
- batch creation,
- coordinator logic,
- worker transformation,
- monitoring/error reporting,
- reconciliation/reporting, and
- limited file-based change tracking.

**Reuse:**

- Python process support such as `concurrent.futures`,
- PostgreSQL storage and transactions,
- a Python web framework such as Streamlit or FastAPI; the final framework choice is not fixed yet.

**Simulate:**

- controlled worker/database failure during feasibility testing.

# 5 Component design and interfaces

## Component responsibility table

| Component | Responsibility | Input | Output or state change |
|---|---|---|---|
| Web Interface | Upload file, display fields, collect mapping, start run, display progress/errors | User actions and CSV | Approved user input and displayed status |
| Schema Mapping/Validator | Check required destination fields and approved mappings | Source headers and user mapping | Approved immutable mapping for a run or mapping error |
| CSV Loader | Read CSV, validate required headers, and identify duplicate source IDs | CSV file | Parsed rows or input error |
| Batch Splitter | Divide one validated run into fixed work units | Valid source rows | Batches of 1 to 100 rows |
| Coordinator | Create runs/batches, atomically claim work, assign batches, collect results, and track retries | Batch records and worker events | Batch states, progress, retry decisions, and run totals |
| Worker | Transform one claimed batch and write its accepted/rejected results | `BatchTask` and approved mapping | `BatchResult` and transactional database changes |
| PostgreSQL Store | Persist migration metadata, accepted destination rows, rejected rows, and reconciliation results | Transactional writes | Committed records or transaction failure |
| Monitoring/Error Reporter | Expose progress, failures, and final totals | Run, batch, worker, and reconciliation state | User-visible status and error information |
| Reconciler | Compare expected source IDs with accepted and rejected results | Source IDs, destination rows, rejected rows | Missing, duplicate, and mismatch counts |
| File Change Tracker | Identify new/changed records in a newer file | Record key plus stored version/hash information | Records selected for later reprocessing |

## Critical operation - PROCESS_BATCH

The critical operation is `PROCESS_BATCH`. It is linked to F3, F4, C1, and C2.

### Input

**Caller:** Migration Coordinator.

A batch task contains:

```text
run_id: non-empty string
batch_id: non-empty string unique within the run
source_rows: list containing 1 to 100 source rows
mapping_id: identifier of the approved mapping
payload_hash: hash of the normalized batch contents
```

Each source row in the first prototype contains:

```text
employee_number: non-empty source ID
full_name: source name value
hire_date: source date value
```

For the first prototype, `mapping_id = employee-fixed-v1`. The mapping is immutable after the run starts.

### Output

A completed result contains:

```text
run_id
batch_id
status = completed
loaded_count
rejected_count
loaded_ids
rejected_rows_with_reasons
elapsed_time
```

A failed or repeated call returns a defined status such as:

```text
batch_failed
batch_in_progress
batch_identity_conflict
```

### State changes

1. Validate the batch identity, size, mapping, and source IDs.
2. Atomically claim `(run_id, batch_id)` so only one worker actively processes the batch.
3. Transform rows in memory into accepted rows and rejected rows.
4. Begin one destination transaction.
5. Write accepted destination rows.
6. Write rejected-row records and reasons.
7. Mark the batch `completed` with its counts and committed payload hash.
8. Commit these related changes together.
9. Return the saved `BatchResult` and update run-level progress.

If the transaction fails before commit, the transaction is rolled back. A separate recovery update marks the batch `failed` when the metadata store is available.

### Errors and caller actions

**Invalid batch or mapping:**  
Reject the operation before a destination transaction begins.

**Name does not fit the split rule:**  
Reject only that row with `name_split_rule`. The remaining valid rows may still be committed when the batch completes.

**Duplicate source ID within the run:**  
Do not silently create a second destination record. Stop or reject the conflicting input and include it in reconciliation.

**Worker or database failure before commit:**  
Roll back the transaction. Zero accepted/rejected results from that transaction become final. The coordinator may retry the same batch.

**Database unavailable:**  
Do not report the batch as completed. Return or record `database_unavailable` and retry only according to the bounded retry policy.

### Repeated or overlapping calls

The stable identity of a batch is `(run_id, batch_id, payload_hash)`.

- If the same completed batch is requested again with the same payload hash, return the saved completed result without inserting the rows again.
- If the same `(run_id, batch_id)` is supplied with different contents, return `batch_identity_conflict`.
- If another worker currently owns a valid processing claim for the batch, do not start a second copy; return `batch_in_progress`.
- Different batches may be processed by Worker 1 and Worker 2 at the same time.
- `employee_id` is unique in the destination, so an accidental duplicate that escapes earlier validation cannot silently create a second employee record.

For the first prototype, a processing claim that has made no progress for 30 seconds is considered stale and may be retried. A batch is retried at most two times before the run requires operator review. These initial values can be reconsidered after implementation evidence.

# 6 Data structure design

The coordinator and PostgreSQL store the records needed to track each migration and protect C1 and C2.

| Record and key | Fields, types, and sample values | Rules and persistence |
|---|---|---|
| `MigrationRun`, keyed by `run_id` | `run_id:string = R001`, `mapping_id:string = employee-fixed-v1`, `status:enum = running`, `worker_count:int = 2` | One run uses one mapping and owns many batches. Saved for the run. |
| `MappingRecord`, keyed by `mapping_id` | `mapping_id:string = employee-fixed-v1`, `rules:object = employee_number -> employee_id; full_name -> first_name + last_name; hire_date -> start_date` | The approved mapping is immutable after the run starts so retries use the same transformation rules. |
| `BatchRecord`, keyed by `(run_id, batch_id)` | `run_id:string = R001`, `batch_id:string = B04`, `row_count:int = 100`, `status:enum = processing`, `worker_id:string? = W2`, `payload_hash:string` | Batch ID is unique within a run. One batch can be actively processed by only one worker. |
| `DestinationEmployee`, keyed by `employee_id` | `employee_id:string = E0101`, `first_name:string = Ava`, `last_name:string = Chen`, `start_date:date = 2021-05-10`, `batch_id:string = B04` | `employee_id` is unique. Accepted rows are persistent destination data. |
| `RejectedRecord`, keyed by `(run_id, source_id)` | `run_id:string = R001`, `source_id:string = E0245`, `batch_id:string = B04`, `reason:string = name_split_rule` | A rejected source ID is saved once with a reason. |
| `ReconciliationReport`, keyed by `run_id` | `total:int = 1000`, `loaded:int = 995`, `rejected:int = 5`, `missing:int = 0`, `duplicate:int = 0`, `mismatch:int = 0` | One final report summarizes the run and checks C1. |

A `MigrationRun` owns many `BatchRecord` entries. Each completed batch can create destination rows and rejected-row records. Every source ID in a completed run must end as either loaded exactly once or rejected with a documented reason.

The coordinator owns batch status and assignment. PostgreSQL is the authoritative store for committed destination rows, rejected rows, and completed batch state. Worker memory is temporary and is not trusted after a worker failure.

The main correctness rules are:

- `(run_id, batch_id)` must be unique.
- `employee_id` must be unique in the destination.
- A completed batch must satisfy `loaded_count + rejected_count = row_count`.
- A source ID cannot be both finally loaded and finally rejected in the same run.
- A batch cannot be marked completed until its destination rows, rejected rows, and completed state commit together.
- If the transaction rolls back, none of those writes are final.

For the classroom prototype, the synthetic input, batch records, rejected records, reconciliation report, and experiment evidence are retained for the full run and grading period.

# 7 Algorithm design and execution

## Critical operation pseudocode

```text
PROCESS_BATCH(run_id, batch_id, source_rows)

    validate batch size and source IDs

    under batch-claim protection:
        if batch is already completed:
            return saved result
        if batch is already being processed:
            return batch_in_progress
        claim batch for this worker

    accepted_rows = empty list
    rejected_rows = empty list

    for each source row:
        if full_name cannot be split into first and last name:
            add row to rejected_rows with name_split_rule
        else:
            transform row and add it to accepted_rows

    begin database transaction

    try:
        insert accepted_rows
        insert rejected_rows
        mark batch completed with counts
        commit transaction
        return completed result

    if worker or database failure occurs before commit:
        rollback transaction
        mark batch failed when possible
        return batch_failed
```

For the first prototype, the coordinator uses one lock around checking and updating the `BatchRecord` claim. The batch claim protects C1 when activities overlap. Worker 1 may process B01 while Worker 2 processes B02, but the same B04 should not be processed by both workers at the same time. A second request for an in-progress B04 does not start another copy. If B04 already completed, the saved result is returned instead of inserting the rows again.

## Normal and interrupted sequences

![Normal and interrupted PROCESS_BATCH sequences](assets/uml_batch_processing_sequences.png)

*Figure 4. Normal and interrupted PROCESS_BATCH sequences for batch B04.*

In the normal case, B04 changes from `queued` to `processing` when claimed, then to `completed` after the accepted and rejected results are saved and the transaction commits.

In the interrupted case, the worker writes rows 1 through 37 and then a worker or database failure occurs before commit. PostgreSQL rolls back the transaction, so B04 is not marked completed and zero final rows from B04 remain. The coordinator retries the same B04 from the beginning. After the successful retry, all 100 source IDs must be accounted for exactly once. This is the same C2 behavior tested by the earlier feasibility spike.

# 8 Failures and security

## Adverse scenarios

| Adverse scenario | Saved state and caller-visible outcome | Recovery or response |
|---|---|---|
| Worker or database failure before commit | Earlier completed batches remain saved. No final rows from the failed B04 transaction should remain. The coordinator/user sees B04 as failed rather than completed. | Roll back B04 and retry the same batch identity. |
| Batch commits but the result message is lost | PostgreSQL already contains the committed rows and completed batch state. The caller may not receive the completion reply. | Look up or repeat the same batch identity; return the saved completed result instead of inserting again. |
| PostgreSQL is temporarily unavailable | Earlier committed data remains. The new batch cannot safely complete, and the caller receives a database-unavailable/failed outcome. | Do not report success. Leave the batch failed or pending for later retry. |

## Plausible misuse cases

| Misuse case | Response |
|---|---|
| Reuse the same batch ID with different row contents | Return `batch_identity_conflict` and preserve the original batch. |
| Provide malformed input or a duplicate source ID | Return an input/duplicate-ID error before final destination data is written and report the reason. |

## Selected adverse case

The Assignment 5 demonstration will use the failure-after-row-37 case. B04 contains 100 rows. The operation is interrupted after row 37 is written but before commit. The expected result is zero committed B04 rows after rollback. The same B04 is then retried and should finish with 100 accounted IDs, 0 missing IDs, and 0 duplicates.

The first prototype does not claim recovery from permanent database loss, host compromise, multi-datacenter failure, or a complete production authentication failure.

# 9 Implementation and feasibility

## Refined minimal implementation path

The implementation will grow in small steps:

1. Run the existing Python/SQLite rollback-and-retry spike for one 100-row batch.
2. Reproduce the same 100-row batch with PostgreSQL.
3. Load 1,000 synthetic employee rows and divide them into ten 100-row batches.
4. Run the ten batches with one worker and verify reconciliation.
5. Run the same workload with exactly two workers.
6. Repeat the row-37 failure in PostgreSQL and verify rollback/retry behavior.
7. Add basic run progress and reconciliation output.
8. Later connect the proven core path to the Semester II web upload, mapping, and change-tracking features.

The main dependencies are Python, PostgreSQL, the fixed employee mapping, synthetic input data, and local worker processes.

## Feasibility experiment

**Question:** Can a 100-row batch fail before commit and then be retried without leaving partial data, missing IDs, or duplicate IDs?

**Procedure:** A small Python experiment created 100 synthetic employee records. It opened one SQLite transaction, intentionally failed after row 37 was written but before commit, rolled back, checked the stored rows, and then retried the complete batch.

**Observed evidence:**

```text
Failure: simulated failure after writing row 37 before commit
Rows stored after rollback: 0
Rows stored after retry: 100
Missing IDs after retry: 0
Duplicate IDs after retry: 0
Rows with incorrect mapped values: 0
```

**Finding and decision:** The limited experiment supports using one 100-row batch as the first transaction and failure unit. A failed pre-commit batch should be rolled back and retried as a whole.

**Limit:** The experiment used SQLite. PostgreSQL, the two-worker path, and the persistent batch-claim rule are still planned and must be tested separately.

## Current implementation status

| Status | Description |
|---|---|
| Implemented and observed | Python/SQLite 100-row rollback-and-retry spike |
| Simulated | Failure after row 37 before commit |
| Planned next | PostgreSQL version of the same batch operation |
| Planned after that | 1,000-row splitter, one-worker/two-worker modes, reconciliation |
| Deferred | Web UI, interactive mapping, richer monitoring UI, file-based change tracking |

# 10 Testing and verification

The tests below are planned. Their expected results are written before they are run.

| Test and requirement | Setup and action | Expected result |
|---|---|---|
| **T1 Normal batch - F3, C1** | Start with an empty destination. Process one valid 100-row batch. | Batch completes. 100 IDs are loaded exactly once, with 0 missing, 0 duplicate, and 0 mapped-value mismatches. |
| **T2 Overlapping batches - C1** | Let Worker 1 process B01 while Worker 2 processes B02. Also try to give B04 to two workers at nearly the same time. | B01 and B02 may run together. Only one worker processes B04. No destination ID is duplicated. |
| **T3 Failure before commit - C2** | Interrupt B04 after row 37 is written but before commit, inspect the destination, then retry B04. | After failure, 0 B04 rows remain committed. After retry, all 100 IDs are accounted for exactly once. |
| **T4 Invalid row - F3, C1** | Include one row whose name cannot be split into first and last name. | The invalid row is rejected with `name_split_rule`; valid rows still complete; reconciliation accounts for every source ID. |

## Baseline and measurement plan

The Q1 baseline is one worker. The comparison is exactly two workers on the same computer.

Use the same 100,000-row synthetic CSV, the same fixed mapping, 100-row batches, and the same PostgreSQL settings. Run five one-worker trials and five two-worker trials. Reset the destination between trials.

For each trial, start a monotonic timer immediately before the first batch is submitted and stop it after the final batch result and reconciliation are complete. Calculate `throughput_records_per_second = 100000 / elapsed_seconds`. Use seconds for elapsed time and records per second for throughput.

For each run record:

```text
worker_mode
elapsed_seconds
throughput_records_per_second
completed_rows
rejected_rows
missing_ids
duplicate_ids
mapped_value_mismatches
```

The main comparison is median throughput. The proposed target remains at least 25% higher median throughput with two workers while still satisfying C1 and C2.

The only actual evidence currently available is the SQLite rollback/retry experiment from Section 9. T1-T4 and the throughput comparison remain planned.

# 11 Operation maintenance and future work

| Risk | How to detect it | Maintenance or next action |
|---|---|---|
| Two workers do not improve throughput enough to justify the extra coordination | Q1 shows similar or worse median throughput than one worker | Keep the one-worker baseline and reconsider batch size or worker design before claiming a performance benefit. |
| Retry or claim logic creates missing or duplicate data | T2/T3 or reconciliation reports missing or duplicate IDs | Stop the run, preserve the evidence, fix the claim/transaction rule, and rerun correctness tests before performance tests. |
| SQLite behavior does not match PostgreSQL behavior | PostgreSQL T3 leaves unexpected state or different transaction errors | Treat the SQLite result as limited evidence and revise the design around the PostgreSQL observation. |

The first operational path is one PostgreSQL batch with one worker and a reconciliation result. After that, add ten batches, the second worker, and the controlled failure case.

A major Semester II change is replacing the fixed mapping with interactive web mapping. `PROCESS_BATCH` should still receive a stable mapping for the run so a retry cannot apply different transformation rules to the same batch.

Only synthetic employee data is required for the classroom prototype. Production authentication, backups, secrets management, and multi-machine fault tolerance remain outside the current evidence.

# 12 Revision history and references

## Revision history

| Revision date | Change to my design | Reason and evidence |
|---|---|---|
| November 6, 2026 | Created the initial Assignment 1 problem, workflow, bounded contribution, and Semester II web-based migration goal. | Assignment 1 required the problem and project boundary to be understandable before later design work. |
| November 13, 2026 | Added the completed-system requirements, correctness rules, performance target, and alternatives. | Assignment 2 required observable requirements and comparison of possible approaches. |
| November 22, 2026 | Selected the custom multi-worker approach, defined 100-row batches and exactly two workers for the first distributed prototype, added architecture/components/interfaces, and completed the batch-failure feasibility experiment. | Feedback from Assignments 1 and 2 required a smaller first end-to-end path, a defined failure unit, a fixed worker comparison, and clearer correctness evidence. |
| November 30, 2026 | Added the migration records, `PROCESS_BATCH` pseudocode, normal/interrupted operation traces, adverse and misuse cases, planned tests, measurement method, and maintenance risks. Refined the implementation path from the SQLite spike to PostgreSQL and then one/two-worker testing. | Assignment 4 requires the data and steps that preserve C1/C2 during normal, overlapping, and failed execution, with expected test outcomes defined before the tests run. |

## Feedback incorporated

The main prior instructor feedback remains reflected throughout the design:

| Prior feedback or direction | Current response |
|---|---|
| The project should be a general migration tool rather than a justice-only reconciliation script. | The Semester II target remains a general web-based data-migration product. |
| The first working path was too broad. | The implementation path begins with one fixed mapping, PostgreSQL, 100-row batches, and the one/two-worker core before web/change-tracking integration. |
| The distributed need was not tied to a specific migration step. | Worker overlap is limited to the processing/loading stage and traced through `PROCESS_BATCH`. |
| C2 did not define a failure unit. | A batch of at most 100 rows is the transaction/failure unit, with explicit rollback/retry behavior in Sections 5-10. |
| Q1 did not fix worker count or repeated-run method. | Section 10 defines one worker versus exactly two workers, five runs each, same 100,000-row workload, reset procedure, median throughput, and correctness checks. |
| F5 was too much for the first path. | File-based change detection remains in Semester II scope but is deferred until the core migration path works. |
| Weekly copies broke design continuity. | Assignment 4 continues the same evolving `DESIGN.md`. |

**Feedback status:** No new written Assignment 3 instructor or peer feedback was included in the materials used for this revision. If new feedback is received, it should be added here and the affected design sections updated before the final Assignment 4 commit/presentation.

## Open question

| Open question | Why it matters | Next action |
|---|---|---|
| Does the proposed atomic batch claim plus PostgreSQL transaction prevent duplicate work when a completed or in-progress batch is repeated? | This is the central overlap condition behind C1 and determines whether retries are safe. | Implement the one-batch PostgreSQL path and run T2/T3 before the throughput benchmark. |
| Does using two workers improve throughput enough to justify the extra coordination while keeping C1/C2 true? | This determines whether the distributed design provides useful benefit over the one-worker baseline. | Run the fixed Q1 comparison after T1-T3 pass. |

## Assistance and reuse

This document is based on my B2 Problem Understanding Paper, the course-provided design template, the Software Project Design Handbook, the Assignment 1 and Assignment 2 feedback, the earlier Assignment 3 design, and the referenced technical documentation. Synthetic data is used for the prototype. The SQLite feasibility spike is labeled separately from planned PostgreSQL and two-worker evidence.

## References

1. Los Angeles County Sheriff's Department. *Integrated Justice Information System - Exhibit A: Statement of Work, RFP 712-SH.* Supports the migration problem, mappings, transformation, validation, reconciliation, and full/incremental migration requirements.

   https://lasd.org/wp-content/uploads/2026/10/Solicitations_RFP712-SH_4_ExhA_100126.pdf

2. Apache Spark. *Cluster Mode Overview.* Supports the existing distributed-processing approach of dividing larger jobs into tasks and coordinating worker processes.

   https://spark.apache.org/docs/latest/cluster-overview.html

3. Apache Spark. *Spark SQL, DataFrames and Datasets Guide.* Supports Spark as an existing structured-data processing alternative.

   https://spark.apache.org/docs/latest/sql-programming-guide.html

4. PostgreSQL Global Development Group. *Transactions.* Supports the design reasoning for grouping destination operations into a transaction.

   https://www.postgresql.org/docs/current/tutorial-transactions.html

5. PostgreSQL Global Development Group. *Constraints.* Supports destination and metadata uniqueness rules.

   https://www.postgresql.org/docs/current/ddl-constraints.html

6. Python Software Foundation. *concurrent.futures - Launching parallel tasks.* Supports the planned local process-based worker model.

   https://docs.python.org/3/library/concurrent.futures.html

7. Amazon Web Services Builders' Library. *Making retries safe with idempotent APIs.* Background for stable operation identity and safe repeated requests.

   https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/

8. Amazon Web Services Builders' Library. *Timeouts, retries and backoff with jitter.* Background for bounded retry behavior.

   https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/

9. OWASP. *Threat Modeling.* Background for connecting misuse cases to affected assets and design responses.

   https://owasp.org/www-community/Threat_Modeling

10. Debezium. *Debezium Connector for PostgreSQL.* Provides a reference for detecting later database changes after an initial snapshot and helps distinguish database CDC from the simpler file-based change tracking planned for this project.

    https://debezium.io/documentation/reference/stable/connectors/postgresql.html

11. CSC 59866 course materials. *Software Project Design Handbook* and *Design Document Template*, Fall 2026. Used for the assignment structure, data-design guidance, failure-model guidance, and test-planning process.
