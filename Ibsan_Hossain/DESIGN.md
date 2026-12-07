# Distributed Data Migration System Design

**Author:** Ibsan Hossain  
**Course:** CSC 59866  
**Selected project and option:** B2 - Reliable Data Exchange for Integrated Justice Records; generalized as a data-migration system  
**Current assignment:** 5  
**Assignment 5 presentation:** December 7, 2026, 6:30 p.m.  
**Last updated:** December 7, 2026  
**Document status:** Assignment 5 - working path and recorded evidence; GitHub CI passed

# Progress note

For Assignment 5, I implemented a command-line migration path that generates synthetic employee rows, divides them into 100-row batches, transforms them with one or two worker processes, saves results transactionally in SQLite, and reconciles IDs and mapped values. The normal 1,000-row run completed without missing, duplicate, or mismatched records. In the selected B0004 adverse test, a controlled failure after row 37 left zero batch rows after rollback, and retry succeeded. GitHub Actions passed both automated tests. Five 100,000-row trials per worker count showed two workers were 2.50% slower at the median, so the proposed 25% improvement was not met. No new Assignment 3 or 4 feedback has been received. Next, I will test PostgreSQL transactions and investigate the performance bottleneck before adding the web interface and change tracking.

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
| Q1 | **Proposed target:** On the same computer, the same 100,000-row synthetic CSV and transformations will be run five times with one worker and five times with exactly two workers. After resetting the destination between runs, the median two-worker throughput should be at least 25% higher in records per second while still satisfying C1 and C2. | Record elapsed time and throughput for every run. Compare the median one-worker and two-worker results and perform reconciliation after each run. | Section 10; initial SQLite benchmark completed, target not met; PostgreSQL evaluation planned |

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

The Assignment 5 CLI uses generated in-memory rows with the same CSV field structure and SQLite instead of PostgreSQL. CSV file import is not exposed through the current CLI. The web upload/mapping interface and F5 change tracking will follow the core path.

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
| Q1: throughput improvement | Baseline only. | Initial SQLite comparison measured a 2.50% decrease with two workers; PostgreSQL evaluation remains planned. | Designed for parallel processing but may add unnecessary complexity for this project. |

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

The long-term Semester II architecture still includes the web UI, interactive mapping, PostgreSQL, monitoring, reconciliation, and later file-based change tracking. Assignment 5 implements only the smallest working path needed to exercise F3, F4, C1, and C2.

## Target Semester II architecture

![Target Semester II system architecture](assets/architecture_view.png)

*Figure 2. Target Semester II system architecture.*

## Assignment 5 working path

The implemented walking skeleton is smaller than Figure 2:

```text
synthetic input -> batch splitter -> worker process(es) transform rows
                -> coordinator writes one batch transaction to SQLite
                -> reconciliation -> command-line summary
```

The command-line program can use one or two worker processes. Workers perform the fixed employee transformation. The coordinator receives the transformed batches and performs the SQLite writes one batch at a time. This differs from the earlier design where workers wrote directly to PostgreSQL; that direct PostgreSQL path is not yet implemented.

![Context view of the migration prototype](assets/context_view.png)

*Figure 3. Earlier prototype context. The Assignment 5 working path uses a command-line entry point and SQLite instead of the web/PostgreSQL boundary.*

## Responsibilities and communication

**Command-line entry point - implemented:** generates the synthetic employee input, chooses one or two workers, optionally injects the selected failure, and prints the final result.

**Batch Splitter - implemented:** divides the input into batches of at most 100 rows.

**Worker processes - implemented:** use Python `ProcessPoolExecutor` to transform separate batches concurrently with the fixed `employee-fixed-v1` mapping.

**Migration Coordinator - implemented:** owns the run, receives transformed batches, writes batches to the destination one at a time, handles the controlled failure/retry, and starts reconciliation.

**SQLite Store - implemented/reused:** persists run metadata, batch state, accepted employee rows, and rejected rows using standard SQLite transactions.

**Reconciler - implemented:** compares expected source IDs with loaded/rejected IDs and reports missing IDs, duplicates, and mapped-value mismatches.

**Web Interface / interactive mapping / PostgreSQL / file change tracker - incomplete or deferred:** these remain part of the larger Semester II product but are not claimed as Assignment 5 evidence.

## Saved state

The implemented SQLite database saves:

- migration run ID, mapping ID, worker count, and run status,
- batch ID, payload hash, row count, counts, and status,
- committed destination employee rows, and
- rejected source rows with reasons.

Reconciliation is computed after the run and printed rather than stored as its own persistent table. The fixed mapping is represented by the constant mapping ID rather than a separate mapping table in this walking skeleton.

## Where parts run

The command-line coordinator and one or two worker processes run on one computer. SQLite is a local file on that computer. The benchmark therefore measures this local walking skeleton only; it is not evidence of production multi-machine behavior.

## Build, reuse, simulate, incomplete, and blocked

| Status | Assignment 5 item |
|---|---|
| Built | batching, fixed transformation, worker-process execution, coordinator persistence, reconciliation, failure injection, benchmark command |
| Reused | Python standard library, `concurrent.futures`, `sqlite3`, hashing/CSV utilities, GitHub Actions runner configuration |
| Simulated | worker/database-style failure after row 37 and before commit |
| Incomplete | PostgreSQL path, concurrent destination writes, interactive mapping, web monitoring |
| Deferred | file-based change tracking, extra input formats, production authentication, multi-machine deployment |
| Verified | hosted GitHub Actions check passed both automated tests on December 7, 2026 |

# 5 Component design and interfaces

## Component responsibility table

| Component | Assignment 5 responsibility | Input | Output or state change |
|---|---|---|---|
| CLI / test driver | Start normal, adverse, or benchmark run | row count, worker count, optional failure point | console result and evidence files |
| Batch Splitter | Divide validated rows | source rows | batches of 1 to 100 rows |
| Worker process | Transform one batch | source rows and fixed mapping | accepted and rejected transformed rows |
| Coordinator | Schedule workers, persist transformed batches, retry selected failure, reconcile | transformed batches and run settings | batch state, destination rows, final summary |
| SQLite Store | Persist current walking-skeleton state | coordinator transaction | committed rows or rollback |
| Reconciler | Compare expected and observed IDs/values | source rows plus SQLite contents | loaded, rejected, missing, duplicate, mismatch counts |

## Critical operation - PROCESS_BATCH

The logical critical operation remains `PROCESS_BATCH`, linked to F3, F4, C1, and C2. In the Assignment 5 implementation it spans two stages: a worker transforms the batch, and the coordinator persists the transformed result.

### Input

```text
run_id: string
batch_id: string
source_rows: 1 to 100 employee rows
mapping_id: employee-fixed-v1
payload_hash: SHA-256 of normalized source rows
```

### Output

```text
status: completed, failed, or batch_identity_conflict
loaded_count
rejected_count
batch_id
```

The run-level output also contains elapsed time, throughput, total rows, loaded rows, rejected rows, missing IDs, duplicate IDs, and mapped-value mismatches.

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

### Repeated and overlapping behavior

Different batches can be transformed by two workers at the same time. Destination persistence is currently serialized by the coordinator, which avoids concurrent SQLite writers in this walking skeleton. A completed repeated batch with the same payload hash returns its saved result instead of inserting again; the same batch ID with a different hash returns `batch_identity_conflict`.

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
        check saved batch identity and payload hash
        begin SQLite transaction
        insert accepted_rows
        insert rejected_rows
        mark batch completed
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

*Figure 4. Design target for normal and interrupted batch transactions. The Assignment 5 walking skeleton preserves the rollback/retry behavior, but the coordinator performs the SQLite transaction after the worker transforms the batch.*

**Normal observed path:** ten 100-row batches were transformed and committed. Reconciliation reported 1,000 loaded, 0 rejected, 0 missing, 0 duplicate, and 0 mismatch.

**Interrupted observed path:** B0004 failed after its 37th destination insert and before commit. SQLite rollback left 0 final B0004 rows. The same B0004 was retried, committed successfully, and the final 1,000-row run again had 0 missing, 0 duplicate, and 0 mismatch.

# 8 Failures and security

## Adverse scenarios

| Scenario | Assignment 5 status | Caller-visible or saved outcome | Recovery |
|---|---|---|---|
| Failure after row 37 before commit | **Observed** | B0004 transaction rolled back; 0 B0004 rows remained; batch recorded failed before retry | retry same B0004 without resetting the database |
| Same completed batch repeated | Implemented logic, not separately reported as Assignment 5 evidence | saved completed result is returned for the same payload hash | no second insert |
| SQLite/database unavailable | Planned, not run | batch must not be reported completed | keep prior committed state and retry only after store is available |

## Misuse cases

The CSV-reading helper checks source headers and duplicate IDs, but CSV import is not exposed by the current CLI, which generates synthetic input. A repeated batch ID with different contents produces `batch_identity_conflict` in the persistence function. Neither misuse case was separately exercised in the recorded Assignment 5 tests.

## Selected adverse case

The selected Assignment 5 adverse test is the controlled B0004 failure after row 37. The setup, observed result, and raw output are saved in [T3 test evidence](evidence/tests.md#t3--failure-and-retry).

This test establishes one chosen failure boundary only. It does not establish recovery from process death, permanent database loss, a real PostgreSQL outage, or every possible ordering of concurrent work.

# 9 Implementation and feasibility

## Working end-to-end path

The Assignment 5 walking skeleton is implemented in [`src/migration_app.py`](src/migration_app.py). It performs a meaningful F3/F4/C1/C2 path from synthetic input through transformation, transactional persistence, retry behavior, reconciliation, and a caller-visible command-line result.

The normal command is:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db normal.db
```

The selected adverse command is:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db adverse.db --fail-batch B0004 --fail-after 37
```

Full prerequisites, commands, expected outcomes, reset behavior, and recovery instructions are in [`README.md`](README.md).

## Earlier feasibility result

The Assignment 3 SQLite experiment used one 100-row batch, failed after row 37 before commit, and observed zero rows after rollback and 100 after retry, with no missing, duplicate, or incorrectly mapped IDs. Assignment 5 extends that earlier transaction check to a ten-batch working path with worker processes and reconciliation. The new recorded evidence is in Section 10.

## Current implementation status

| Status | Item |
|---|---|
| Implemented and observed | 1,000-row normal path, two worker-process transformation, SQLite batch transactions, reconciliation |
| Implemented and observed | B0004 row-37 rollback and retry |
| Implemented and observed | one-worker versus two-worker 100,000-row benchmark command |
| Reused | Python standard library, `ProcessPoolExecutor`, SQLite, GitHub Actions configuration |
| Simulated | selected pre-commit failure after row 37 |
| Incomplete | PostgreSQL, persistent concurrent batch-claim protocol, web upload/mapping, richer monitoring UI |
| Deferred | file-based change tracking, extra formats, production authentication, multi-machine deployment |
| Verified CI | GitHub Actions passed both automated tests; revision and output recorded in [CI evidence](evidence/ci.md) |

## Automated check and CI

The repository contains [`tests/test_migration.py`](tests/test_migration.py) and [`.github/workflows/ibsan-migration-ci.yml`](../.github/workflows/ibsan-migration-ci.yml). The workflow runs from the `Ibsan_Hossain` project directory:

```text
python -m unittest discover -s tests -v
```

The hosted workflow **Ibsan migration-ci** passed on December 7, 2026, for commit `413234748f106ec7952e8ab38c6516e744aaf18c` on `main`. Both `test_normal_end_to_end` and `test_failure_after_row_37_rolls_back_then_retries` passed with `Ran 2 tests in 0.486s` and `OK`. The check ran on GitHub Actions with Python 3.13. [Recorded CI output](evidence/ci.md) · [Successful hosted run](https://github.com/huee2001/Senior-Project-I-Peer-Group/actions/runs/47931704578). The check covers the current SQLite prototype, not the planned PostgreSQL system.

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

## Remaining planned tests

The earlier T2 concurrent same-batch claim test is still planned because the current SQLite implementation serializes destination persistence at the coordinator instead of allowing concurrent writers. T4 invalid-row behavior is implemented by the transformation rule but was not selected as one of the two required Assignment 5 observed tests.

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

# 11 Operation maintenance and future work

## Startup and normal run

From the `Ibsan_Hossain` project directory, run:

```bash
python src/migration_app.py demo --rows 1000 --workers 2 --db normal.db
```

Use Python 3.13; no third-party packages are needed. A healthy run ends with zero missing, duplicate, and mismatch counts. If one of those counts is nonzero, the run should not be treated as a successful migration result.

## Recovery for the selected failure

Run the documented adverse command from `README.md`. The failure is injected before commit, so SQLite rolls back B0004. The program checks that zero B0004 destination rows remain and retries the same batch. This recovery keeps earlier successfully committed batches; deleting the whole database would be a clean reset, not recovery evidence. If the process stops unexpectedly or SQLite becomes unavailable, preserve the database and error output for inspection. Resume after a process crash is not implemented. Restore access to the store, then start a new independent test with a fresh database path and verify reconciliation. The demo replaces the database at its specified path, so do not use a database containing evidence that must be preserved.

## Main risks and next actions

| Risk or limitation | Current evidence | Next action |
|---|---|---|
| Two workers do not improve the current simple path | observed median was 2.50% lower | profile worker/process overhead and repeat later with PostgreSQL or a more representative transformation workload |
| SQLite differs from planned PostgreSQL | SQLite normal/adverse path passes | implement the same transaction boundary in PostgreSQL and rerun T1/T3 |
| Concurrent destination writers are not exercised | coordinator serializes SQLite writes | implement/test the persistent batch-claim protocol before claiming same-batch concurrency safety |
| Web and mapping layers are absent | explicitly incomplete | connect the proven core path to the Semester II web UI after the storage path is stable |

A likely Semester II change is replacing the fixed mapping with a user-approved mapping. The mapping must remain immutable for one run so a retry cannot apply different transformation rules to the same batch.

# 12 Revision history and references

## Revision history

| Revision date | Change to my design | Reason and evidence |
|---|---|---|
| November 6, 2026 | Created the initial Assignment 1 problem, workflow, bounded contribution, and Semester II web-based migration goal. | Assignment 1 problem framing. |
| November 13, 2026 | Added requirements, correctness rules, performance target, and alternative comparison. | Assignment 2. |
| November 22, 2026 | Selected the custom multi-worker approach, defined 100-row batches, architecture, interface, and feasibility spike. | Assignment 3. |
| November 30, 2026 | Added records, pseudocode, normal/interrupted traces, failure/misuse cases, planned tests, and measurement method. | Assignment 4. |
| December 6-7, 2026 | Implemented the CLI working path, normal/adverse tests, benchmark and README. Reconciled Sections 4-8 with SQLite/coordinator persistence, recorded the unmet throughput target, and verified the hosted GitHub Actions run. | Assignment 5; [test evidence](evidence/tests.md), [benchmark](evidence/benchmark.md), [CI evidence](evidence/ci.md). |

## Feedback incorporated

| Prior feedback or direction | Assignment 5 response | Status / remaining action |
|---|---|---|
| Generalize beyond justice records. | Sections 1 and 4 retain the general migration product and use synthetic employee data. | Addressed in design; web product remains planned. |
| Narrow the first working path. | Sections 4 and 9 implement the fixed mapping, 1,000 rows, 100-row batches and local workers. | Working SQLite path; PostgreSQL and CSV import remain incomplete. |
| Tie distributed work to a specific migration stage. | Sections 4-7 identify overlapping worker transformations and serialized coordinator writes. | Transformation implemented; concurrent destination loading untested. |
| Define the C2 failure unit. | Sections 6-10 specify a 100-row maximum transaction and record the row-37 rollback/retry. | Observed in SQLite; repeat in PostgreSQL. |
| Fix the worker count and repeat method for Q1. | Section 10 records five trials each with one and two workers, equal workload and median throughput. | Initial benchmark completed; 25% target not met. |
| Defer F5 until the core path works. | Sections 1, 4 and 11 keep file-based change tracking in Semester II. | Deferred as planned. |
| Maintain one evolving DESIGN.md. | Assignment 5 updates the existing document with relative links to code and evidence. | Addressed. |

**Assignment 3 and 4 feedback status:** No new instructor feedback has been received for these checkpoints. The earlier feedback above remains the basis for the current revisions. Any later feedback will be recorded with the corresponding design changes.

## Open questions

| Open question | Why it matters | Next action |
|---|---|---|
| Will PostgreSQL change the rollback/retry behavior observed with SQLite? | PostgreSQL is the planned Semester II destination. | implement the same 100-row transaction and rerun T1/T3 |
| Can two workers become beneficial with a more representative storage/transform workload? | the current measured median was 2.50% slower with two workers | profile the current path, then repeat under PostgreSQL and/or a heavier justified transformation |
| Does the persistent batch-claim design prevent same-batch overlap with concurrent writers? | current coordinator serialization avoids rather than exercises that race | implement and run the earlier T2 overlap test |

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

5. CSC 59866 course materials. *Software Project Design Handbook* and *Design Document Template*, Fall 2026. Used for the Assignment 5 walking-skeleton, CI, test, benchmark, and evidence requirements.
