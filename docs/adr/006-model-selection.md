# English-to-Vietnamese model selection

**Status** Accepted for the Phase 1 CPU proof of concept.

## Context

The Windows CPU baseline needs a local English-to-Vietnamese checkpoint with a reproducible tokenizer and INT8 conversion. Helsinki-NLP's [OPUS-MT EN–VI checkpoint](https://huggingface.co/Helsinki-NLP/opus-mt-en-vi/tree/989c9fb9ec63987901022baf0182dcec3e149be6) supplies Marian weights and separate source and target SentencePiece models. The model config sets a 512-position limit.

## Decision

Pin `Helsinki-NLP/opus-mt-en-vi` to `989c9fb9ec63987901022baf0182dcec3e149be6`. Convert the official Hugging Face files to CTranslate2 INT8 in the explicit setup environment. The [manifest](../../resources/model-manifest.json) pins the source SHA-256 hashes and records the expected local artifacts. Moses punctuation normalization is applied to English inputs, and the `>>vie<<` and `</s>` tokens count against the input budget. The provider defaults to a 256-token input budget and one CTranslate2 inference worker.

## Alternatives considered

- The model card links an original Marian archive that returned HTTP 404 during evaluation. The pinned Hugging Face checkpoint remains available and can be converted locally with a separate PyTorch CPU environment.
- [HPLT EN–VI](https://huggingface.co/HPLT/translate-en-vi-v2.0-hplt_opus) is an alternative with a separate CC-BY-4.0 release and Marian format. It was reviewed as a fallback. Argos packages remain an option if the selected provider proves inadequate on a larger reference set.

## Consequences

Package metadata and setup scripts can be versioned independently of local weights. The runtime loads only CTranslate2 artifacts and SentencePiece tokenizers. See the [evaluation record](../MODEL_EVALUATION.md) for offline evidence and known language limitations.
