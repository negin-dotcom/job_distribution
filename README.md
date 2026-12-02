[![CI](https://github.com/negin-dotcom/job_distribution/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/negin-dotcom/job_distribution/actions/workflows/ci.yml)

# Job Distribution System
## An asynchronous job distribution system built with Python, Postgresql, and Redis Streams.
## This project aims to provide a way to create, store, and distribute background jobs to workers.
> Status: Early Development

# Architecture
- Python -> application logic
- PostgreSQL -> persistent storage, and source of truth for jobs
- Redis Streams -> job distribution
- SQLAlchemy -> asynchronous database access
- Alembic -> database schema migrations
- Pytest -> automated testing

# Job Lifecycle
1. Creating and storing jobs in PostgreSQL.
2. Retrieving pending jobs that have not yet been published.
3. Publishing job IDs to a Redis Stream.
4. Recording the publication timestamp in PostgreSQL using `published_at`.

# Environmental Configuration 
## For security reasons, `.env_example` is provided instead of `.env`.

1. Create `.env` file exactly where `.env_example` resides.
2. Copy its contents into `.env`.
3. Replace `your_password` with your actual PostgreSQL password.
