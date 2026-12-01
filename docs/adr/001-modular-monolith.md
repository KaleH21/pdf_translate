# Modular monolith

**Status** Accepted for the baseline design.

## Context

The product needs separate UI and backend responsibilities on a single local machine.

## Decision

Keep one backend codebase with API and worker entry points, plus a separate Next.js frontend.

## Alternatives considered

A single web process would couple requests to compute. Microservices would add deployment overhead.

## Consequences

Keep processing modules independent of routes and share the domain model between the API and worker.
