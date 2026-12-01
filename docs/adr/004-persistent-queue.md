# Persistent translation queue

**Status** Accepted for the baseline design.

## Context

Large documents must keep making recoverable progress across application restarts.

## Decision

Persist jobs and checkpoints in SQLite. Use transactional claims and expiring leases, with one dedicated worker initially.

## Alternatives considered

An in-memory queue loses jobs on restart. An external broker adds operational dependencies.

## Consequences

Verify recovery of expired claims and idempotent segment updates. Serve progress from persisted state.
