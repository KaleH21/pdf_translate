# CPU translation runtime

**Status** Accepted for the baseline design.

## Context

Target machines have 8–16 GB RAM and runtime must be offline.

## Decision

Use CTranslate2 on CPU, prefer INT8 where supported, and load one model per worker.

## Alternatives considered

Unquantized inference remains a benchmark baseline. GPU and remote inference fall outside project constraints.

## Consequences

Measure quality, throughput, and memory. Keep model conversion dependencies out of routine inference.
