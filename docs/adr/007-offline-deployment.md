# Offline deployment

**Status** Accepted for the baseline design.

## Context

Documents and translated content remain on the user's machine.

## Decision

Separate explicit dependency and model setup from offline runtime. Bundle or provision local fonts, viewer assets, and OCR language data.

## Alternatives considered

Runtime CDNs, implicit downloads, and cloud inference conflict with offline and privacy requirements.

## Consequences

Verify startup and representative workflows without network access after setup.
