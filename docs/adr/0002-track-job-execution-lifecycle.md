# ADR-0001: Track Job Execution Lifecycle

- Status: Accepted 
- Date: 2026-12-09

## Context 
A job can be executed multiple times because of retries.
Tracking execution information directly on the Job would make it difficult to maintain the history of individual execution attempts.


- A job can be published, consumed, and processed.
- An execution attempt can complete successfully or fail.
- A Failed job may be executed again in another attempt.

We need to track execution timestamps and attempt numbers.

## Decision
Another model called `JobExecution` is introduced.
Each execution record belongs to a Job.

Tracked fields are:
- job_id
- status
- attempt_number
- started_at
- finished_at


Execution statuses are:
- PENDING
- PROCESSING
- COMPLETED
- FAILED

How it works?
1. Starting an execution creates a new `JobExecution` record.
2. The initial execution status is `PROCESSING`.
3. The `attempt_number` is the job's retry_count plus one.
4. When the execution reaches `COMPLETED` or `FAILED`, its `finished_at` timestamp is populated.
5. The original `started_at` remains unchanged.

## Consequences
### Advantages
- Maintains execution history across multiple attempts.
- Separates job lifecycle from execution lifecycle.

### Disadvantages
- Introdues an additional database model and relationship.
- Requires managing execution records and their lifecycle independently.