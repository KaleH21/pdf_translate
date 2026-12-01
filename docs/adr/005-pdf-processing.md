# Incremental PDF processing

**Status** Accepted for the baseline design.

## Context

Native and scanned PDFs need different extraction paths and original-layout reconstruction can fail.

## Decision

Use page-based extraction, selective OCR, and structured page and block records. Ship reflowed export first.

## Alternatives considered

Whole-document processing raises peak memory. Layout-first export makes a usable first release depend on complex reconstruction.

## Consequences

Test reading order, malformed inputs, and Vietnamese font rendering. Retain stable source locations.
