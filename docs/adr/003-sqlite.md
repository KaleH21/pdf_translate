# Local SQLite storage

**Status** Accepted for the baseline design.

## Context

The app needs transactional metadata storage without a database service.

## Decision

Use SQLite on local disk, with Alembic migrations and WAL where appropriate. Store large documents on disk.

## Alternatives considered

A network database adds an operating dependency. Flat files complicate transactional state updates.

## Consequences

Keep writer transactions short and test migration, recovery, and contention.
