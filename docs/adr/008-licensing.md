# Dependency and model licensing

**Status** Model provenance recorded for Phase 1. PDF and font assessments remain open.

## Context

Distribution obligations can differ for Python packages, model weights, and font files.

## Decision

Record each selected asset's version or revision, license, and distribution obligations before adoption. Pay particular attention to PDF extraction libraries and model weights.

The exact [Helsinki-NLP Hub revision](https://huggingface.co/Helsinki-NLP/opus-mt-en-vi/tree/989c9fb9ec63987901022baf0182dcec3e149be6) declares Apache-2.0 for the published checkpoint. The [model manifest](../../resources/model-manifest.json) covers the weights and tokenizer files downloaded from that revision. Model data and locally converted artifacts live under `data/`. A release that ships a converted checkpoint must retain applicable attribution and notices, include the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), and identify the INT8 conversion as a modification. Keep the provenance of the publisher's archived Marian release separate from the Hub files used here.

## Alternatives considered

If a component conflicts with the distribution requirements, evaluate compatible alternatives behind the relevant module boundary.

## Consequences

Complete the license inventory as dependencies are selected. Record evidence and open questions before packaging.
