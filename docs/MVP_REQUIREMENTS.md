# PDF translation MVP

This specification defines the Phase 2 release of [DocuTranslate](../system.md). Phase 0 establishes the application and storage. Phase 1 supplies a verified offline English-to-Vietnamese provider. The [task board](../TASKS.md) tracks implementation and the [acceptance scenarios](MVP_ACCEPTANCE.md) define observable release behavior.

## User and outcome

A student, researcher, or engineer working locally can upload an English technical PDF, follow its translation, inspect both versions, and download a readable Vietnamese PDF for offline reading. English is the fixed source language and Vietnamese is the fixed target language in this release.

## Supported documents and output

| Area | MVP behavior | Later scope |
| --- | --- | --- |
| Input | Unencrypted PDFs with extractable, predominantly single-column text. Translate every supported page in source order. Record genuine blank pages and keep their source page numbers. Reject invalid, encrypted, or oversized uploads. | Page-range selection, OCR for scanned and mixed documents, and advanced reading order. |
| Text | Retain headings, paragraphs and lists where extraction can identify them. Keep identifiable code blocks and standalone formula blocks verbatim when available as reliable native text. Preserve numbers, units, bracketed numeric citations and reliably delimited inline technical spans in supported prose. | Broader detection and validation of technical spans, configurable glossaries, translation memory, and manual segment editing. |
| Layout | Compare the original PDF with translated content grouped by source page. Export a reflowed PDF with source page references and a local font that renders Vietnamese. | Complex tables, figures and graphical formulas, approximate source layout, and bilingual exports. |
| Job controls | Persist stages and results, recover interrupted work from committed checkpoints, and reconnect to current progress. Show failed jobs and their affected locations. | User-controlled pause, resume, cancellation, and retry. |

Treat formulas and code as protected content before text normalization can change them. Validate preserved values exactly, including leading zeroes, symbols, and code whitespace where extraction can reconstruct it. If a protected segment fails validation, retain the source segment and show a failure at its source location. A fixture-backed baseline is required for P2. Phase 3 expands detection and QA beyond these supported cases. When a document contains complex content, show the known limitation and surface detected content loss or uncertain extraction at the affected source location. Reliable detection of all unsupported layouts is outside the MVP.

## Business rules

| ID | Rule |
| --- | --- |
| MVP-01 | Upload validates actual PDF content and configured resource limits before publishing a document. Rejected uploads leave no visible record or retained source file. The original preview is available after a successful upload. |
| MVP-02 | Creating a job requires a valid stored document and ready local model assets. Keep one translation job per uploaded document. Repeated start requests return the existing job even if model readiness has changed. A failed job remains available for inspection. |
| MVP-03 | Persist stable source page, block and segment locations. Show the current persisted stage and translation counts when available. An unknown total is shown as indeterminate. A reconnect or restart reloads committed progress. |
| MVP-04 | A confirmed blank page is accounted for without translation. A nonblank page with no usable text, a detected loss of relevant content, a failed segment, or a protected-content mismatch makes the job fail. Preserve committed results and show affected source locations when known. A PDF with no translatable text fails with an explicit reason. |
| MVP-05 | A job completes after every nonblank supported page is accounted for and all required segments are translated or preserved verbatim and validated. Partial results are viewable with an incomplete label. Export is available only for a completed translation. |
| MVP-06 | Generate one reflowed Vietnamese PDF per completed translation. Track export status separately. Export failure leaves the completed translation and its preview available. The user can request export again after a failed generation. |
| MVP-07 | The user can delete a document and its associated local artifacts once processing has stopped. While translation or export is queued or running, show that the document is busy. After deletion, the document, its job, and its export are unavailable. |
| MVP-08 | After explicit setup, the full flow operates without network access using local models, viewer assets, and fonts. Bind to localhost by default, restrict cross-origin requests, disable execution of embedded PDF actions, and keep document text out of logs. |

## Resource limits and release evidence

- Bound upload bytes, parser work, page and token batches, and temporary disk use. Set and document the effective defaults and configuration points during implementation, with smoke-test evidence on the Windows CPU baseline. Apply configured resource limits and process long documents incrementally.
- The P2 release requires the [acceptance scenarios](MVP_ACCEPTANCE.md), including an offline real-model run and a Vietnamese export check. Routine CI uses deterministic fixtures and a provider double. Model baseline measurements are recorded under the [Phase 1 evaluation plan](MODEL_EVALUATION.md).
