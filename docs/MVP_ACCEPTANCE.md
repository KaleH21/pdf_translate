# MVP user flows and acceptance

Use the scenarios below to verify [MVP requirements](MVP_REQUIREMENTS.md) against the [API contract](MVP_API_CONTRACT.md). Generate synthetic PDFs for repeatable tests. Use provider doubles in ordinary CI and record real-model evidence separately after explicit local setup.

## User flow

| Step | User action | Required feedback |
| --- | --- | --- |
| Dashboard | See local documents and start a new translation. | Show actual recent documents and job states, with an empty state for a fresh installation. |
| Upload | Choose or drop a PDF and confirm English to Vietnamese. | Show validation or storage errors beside the upload control. After acceptance, show the source preview. If model assets are missing or incompatible, explain how to complete local setup and keep Start unavailable. |
| Translate | Start the job and follow progress. | Show the current stage, known counts, and connection state. After a reload or reconnect, restore the persisted status. |
| Review | Inspect the source PDF and translated text by source page. | Keep source page references visible. Identify blank, unsupported, and failed content. Label committed output from a failed or ongoing job as incomplete. |
| Export | Request a Vietnamese PDF and download it when ready. | Make Export available after translation completes. Show generation status, download availability, or an export failure and the option to generate again. |
| Delete | Confirm deletion from the document view or dashboard. | Explain that local source and results will be removed. Show busy or cleanup errors, then remove the document from the dashboard on success. |

## Acceptance scenarios

| ID | Requirement | Given and when | Expected result | Verification |
| --- | --- | --- | --- | --- |
| AC-01 | MVP-01, MVP-02 | A valid two-page native PDF is uploaded and two start requests are submitted for the same document. | One document and one job are visible. Both requests identify the same job. The original PDF is available for preview. | API integration and browser flow with a provider double. |
| AC-02 | MVP-01, MVP-08 | Upload a non-PDF renamed with a `.pdf` extension, a malformed PDF, an encrypted PDF and a payload over the configured byte limit. | Each receives the documented error. The dashboard gains no document and storage gains no retained source file. | API and filesystem integration. |
| AC-03 | MVP-02 | Local model files are absent or incompatible, then the user opens an uploaded document and attempts to start. | The UI explains the missing prerequisite. A direct API request returns `MODEL_NOT_READY` and creates no job. | API and browser checks with controlled asset states. |
| AC-04 | MVP-03 | A fixture resolves over multiple batches. Disconnect progress, resume watching, then restart the worker after a committed batch. | Progress is restored from persisted data. Recovery reuses page, block and segment IDs, produces one result per source position and preserves already committed work. An expired claim cannot write results. | Worker recovery integration and browser reconnect test. |
| AC-05 | MVP-04, MVP-05 | Translate a two-page text fixture with an additional genuinely blank page. Repeat with a mixed fixture containing an image-only page and with an entirely blank PDF. | The blank page in the first fixture is recorded with its source page number, and supported content can be exported. The image-only page causes a located `UNSUPPORTED_PAGE` failure. The entirely blank PDF fails with `NO_TRANSLATABLE_TEXT`. Neither failed run can be exported. | Extraction and job integration with generated fixtures. |
| AC-06 | MVP-04, MVP-05 | Translate a fixture containing `3.50 V`, `[12]`, a delimited inline code span, a standalone formula and a native code block. Repeat with a provider double that drops a protection marker or fails after committing a batch. | Successful output contains the exact protected values and original code formatting supported by the fixture. Failed segments show a reason and location. Committed results remain viewable as incomplete and export is blocked. | Protection tests and pipeline integration. |
| AC-07 | MVP-05, MVP-06 | Complete a translation, request export twice, and simulate an export failure before generating it again. | Duplicate requests refer to one export record. An incomplete artifact stays unavailable. The translation stays completed and the regenerated PDF can be downloaded. Source page references and all expected content are present. Vietnamese diacritics render legibly. | Export integration and visual inspection of a synthetic fixture. |
| AC-08 | MVP-07 | Attempt deletion during active processing, then after completion. Repeat after injecting a cleanup failure. | The first attempt returns `DOCUMENT_BUSY`. After work stops, deletion removes access to the source, job and export. The interrupted cleanup can be retried and leaves no document artifacts. | API, database and filesystem integration. |
| AC-09 | MVP-08 | Perform explicit setup, disconnect external networking and run the full browser flow on Windows with the real CPU model. | Upload, progress, previews and reflowed PDF download work. Browser requests use local origins and runtime makes no external network requests. The Vietnamese PDF is readable. | Separate real-model offline smoke test. |
| AC-10 | MVP-01, MVP-08 | Submit a PDF with a path-like filename, exercise a configured parser work limit, and attempt a state-changing request from an unapproved browser origin. | Storage uses a generated key within its root. The parser stops within its configured bound and reports a controlled failure. The cross-origin request cannot mutate state. Diagnostic logs contain no source or translated document text. | API and worker integration with filesystem and log checks. |

## Release evidence

Record the fixture revision, platform, actual result, and evidence location for each scenario. Record the model revision and effective resource limits with AC-09. Keep model weights, private documents, and generated exports out of Git. An unavailable mandatory check keeps the affected task open.

### Phase 2 Windows verification

Verified on Windows with Python 3.13.15, Node.js 24.19.0, pnpm 10.15.0, and the local Chrome channel. The reproducible inputs are the Phase 2 [Python fixture generator](../apps/api/tests/pdf_fixtures.py) and [Playwright fixture generator](../apps/web/e2e/translation.spec.ts). Browser fixtures use a separately migrated data directory and worker process.

| Scenarios | Result and evidence |
| --- | --- |
| AC-01, AC-02, AC-03 | Passed. API tests verify accepted uploads, validation failures, source bytes, duplicate jobs, and model readiness states. Playwright verifies upload, an invalid-file error, the source canvas, and a disabled Start action when assets are missing. |
| AC-04 | Passed. The worker test interrupts processing after the first committed batch, expires the claim, and verifies that recovery keeps prior IDs and rejects stale writes. Playwright interrupts the SSE subscription and restores the job after reload. |
| AC-05, AC-06 | Passed. Fixtures cover blank and image-only pages, exact quantities, citations, formulas and code, marker mismatch, source fallback, and a blocked export. Playwright verifies that committed partial output stays visible and the failure links to the affected page. |
| AC-07, AC-08 | Passed. A simulated export failure leaves the translation complete and permits retry without a second record. Tests check Vietnamese text, source labels, busy deletion, hidden resources during cleanup, and cleanup retry. Playwright reopens a completed export, downloads the PDF, and deletes the document. |
| AC-09 | Passed with process-scoped network isolation. The actual pinned OPUS-MT INT8 model was used with a 256-token input limit, one segment per test batch, two CPU threads, and default PDF input limits. Python rejected non-loopback socket connections and name resolution, Next.js and Chrome used a loopback-only proxy configuration, and Playwright observed no external page requests. The downloaded two-page PDF retained Vietnamese diacritics, source-page references, and `3.50 V [12]`. The first page was also rendered and inspected. |
| AC-10 | Passed. Tests check generated storage keys, rejection of an unapproved origin, configured page limits, and termination of an overdue parser child. Log checks verify that source and translated fixture text are absent. |

The model revision is `989c9fb9ec63987901022baf0182dcec3e149be6`. See [effective limits and reproduction commands](DEVELOPMENT.md#configuration-and-storage) and the [integration tests](../apps/api/tests/test_pdf_mvp.py).
