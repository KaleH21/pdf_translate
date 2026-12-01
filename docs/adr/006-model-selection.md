# English-to-Vietnamese model selection

**Status** Proposed, checkpoint decision pending.

## Context

The preferred OPUS-MT candidate in the brief requires verification of availability, language pair, and licensing.

## Decision

Adopt a checkpoint only after recording its exact revision, license, tokenizer compatibility, and successful offline CPU inference.

## Alternatives considered

Evaluate compatible OPUS-MT checkpoints and Argos Translate language packages if the preferred candidate is unsuitable.

## Consequences

Record the final result in this ADR and the model manifest. Defer claims about accuracy and resource use until measured.
