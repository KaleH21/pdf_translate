# Dependency and model licensing

**Status** Model, PDF parsing, viewer, export, and font provenance recorded for Phases 1 and 2.

## Context

Distribution obligations can differ for Python packages, model weights, and font files.

## Decision

Record each selected asset's version or revision, license, and distribution obligations before adoption. Pay particular attention to PDF extraction libraries and model weights.

The exact [Helsinki-NLP Hub revision](https://huggingface.co/Helsinki-NLP/opus-mt-en-vi/tree/989c9fb9ec63987901022baf0182dcec3e149be6) declares Apache-2.0 for the published checkpoint. The [model manifest](../../resources/model-manifest.json) covers the weights and tokenizer files downloaded from that revision. Model data and locally converted artifacts live under `data/`. A release that ships a converted checkpoint must retain applicable attribution and notices, include the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), and identify the INT8 conversion as a modification. Keep the provenance of the publisher's archived Marian release separate from the Hub files used here.

- [pdfplumber](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt) and [pdfminer.six](https://github.com/pdfminer/pdfminer.six/blob/master/LICENSE) use MIT terms. [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) offers AGPL and commercial licenses.
- [ReportLab open source](https://docs.reportlab.com/developerfaqs/) uses BSD terms. [PDF.js](https://github.com/mozilla/pdf.js/blob/master/LICENSE) uses Apache-2.0. Preserve package and bundled asset notices in redistributions. Exact software versions are recorded in the dependency lockfiles.
- The static Noto export fonts are from [notofonts/noto-fonts at ffebf8c1](https://github.com/notofonts/noto-fonts/tree/ffebf8c1ee449e544955a7e813c54f9b73848eac/hinted/ttf). The original [OFL 1.1 notice](../../resources/fonts/OFL.txt) accompanies the unmodified fonts and permits PDF embedding.
  - Noto Sans Regular renders translated prose and Vietnamese diacritics.
  - Noto Sans Mono Regular preserves the visual alignment of code blocks.
  - Noto Sans Math Regular covers mathematical symbols outside the primary fonts.
- Phase 3 uses [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz/blob/main/LICENSE) under MIT terms. The pinned wheel declares MIT in its package metadata. Preserve the license notice when redistributing it.
- Phase 4 uses [Tesseract](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE) and [Tesseract.js](https://github.com/naptha/tesseract.js/blob/master/LICENSE.md) under Apache-2.0. Language pack provenance is recorded in the [OCR manifest](../../resources/ocr-language-manifest.json). [pypdfium2 and PDFium](https://pypdfium2-team.github.io/pypdfium2/readme.html#licensing) carry their Apache-2.0 or BSD licensing and third-party notices. Preserve the font, PDF engine, OCR engine, and language data notices when redistributing the corresponding components.

## Alternatives considered

If a component conflicts with the distribution requirements, evaluate compatible alternatives behind the relevant module boundary.

## Consequences

Complete the license inventory as dependencies are selected. Record evidence and open questions before packaging.
