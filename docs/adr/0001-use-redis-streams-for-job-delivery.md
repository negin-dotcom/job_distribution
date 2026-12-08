# ADR-0001: Use Redis Streams for Job Delivery

- Status: Accepted 
- Date: 2026-12-08

## Context 
A mechanism is needed to distribute jobs to workers asynchronously.

First of all, jobs must be stored somewhere. This place is database, which is the source of the truth.

PostgreSQL is used as the primary database for persistent job storage.
However, directly polling the database for jobs is not an ideal approach.

Therefore, a dedicated message delivery mechanism is needed.

## Decision
`Redis Streams` are used for job delivery.

The architecture preserves the separation of concerns:
- `PostgreSQL`: Stores jobs and their persistent state.
- `Redis Streams`: Holds messages representing jobs waiting to be processed.
- `Redis Consumer Groups`: Distribute messages among workers.
- `Job Executor`: Executes jobs according to their job type.

Each Redis message has a job id.
Messages are acknowledged after successful execution using `XACK`.

## Consequences
### Adcvantages
- Supports multiple consumer groups through consumer groups.
- Provides message acknowledgement.
- Separates persistent storage from message delivery.
- Supports asynchronous job processing.

### Disadvantages
- Requires maintaining both PostgreSQL and Redis.
- Publishing to Redis and updating PostgreSQL are not part of one atomic transaction, so failure handling is necessary.