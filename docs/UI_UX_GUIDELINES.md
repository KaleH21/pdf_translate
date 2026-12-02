# DocuTranslate MVP UI/UX guidelines

Use this specification for the Phase 2 browser experience. The [MVP requirements](MVP_REQUIREMENTS.md) define release scope, the [API contract](MVP_API_CONTRACT.md) defines server behavior, and the [acceptance scenarios](MVP_ACCEPTANCE.md#acceptance-scenarios) define release evidence.

## Screens and navigation

| Surface | What users see | Primary action and result |
| --- | --- | --- |
| Dashboard | Recent local documents with file name, page count, upload date, and translation status. Show loading, a first-use empty state, and a list error with a reload action. Use the document list cursor to load more records. | **Tải PDF lên** opens the upload form. Selecting a document opens its workspace, including when the job is active or failed. |
| Upload | A file picker with drag-and-drop as a second input method, selected file name, fixed **Tiếng Anh → Tiếng Việt**, and validation feedback. Show the upload request state and prevent duplicate submission while it is pending. | **Tải PDF lên** submits the file. Open the workspace on acceptance. Keep the form open with a clear corrective action when rejected. |
| Document workspace | Back link, document name, model readiness before starting, job stage, source page controls, original PDF, and Vietnamese preview. Show export actions and document deletion as defined below. | **Bắt đầu dịch** starts work when the model is ready. The same workspace supports monitoring, review, and download. |

Phase 2 covers native-text PDF upload, English-to-Vietnamese translation, review by source page, reflowed PDF export, and local deletion. Glossary, translation memory, OCR, page ranges, inline editing, and user controls for pausing, cancelling, or retrying translation belong to later phases. The images in `ui/` provide references for document lists, side-by-side reading, and status cues. Use DocuTranslate's own labels and layout.

### Dashboard and upload wireframes

```text
Tài liệu                                            [Tải PDF lên]
Tên tài liệu                 Số trang    Ngày tải lên    Trạng thái
measurement-notes.pdf        12         02/12/2026      Đang dịch
[Xem thêm]
```

The file name is the link into the workspace. Show **Chưa có tài liệu** with the upload action when the list is empty. Show **Xem thêm** when the response contains a next cursor.

```text
Tải PDF lên
Tiếng Anh → Tiếng Việt
[Chọn tệp PDF]  hoặc thả tệp vào đây
measurement-notes.pdf
(Validation feedback appears beside the picker)
[Hủy]                                      [Tải PDF lên]
```

Enable submission when a file is selected and no upload is pending. After successful validation and storage, the workspace handles model readiness and translation start.

### Workspace wireframe

```text
← Tài liệu       measurement-notes.pdf
Tiếng Anh → Tiếng Việt     Đang dịch · 24/80 đoạn đã xử lý
[Trang trước]                  Trang gốc 4 / 12                [Trang sau]
┌─────────────────────────────────┬─────────────────────────────────┐
│ PDF gốc                         │ Bản dịch tiếng Việt             │
│                                 │ Bản dịch chưa hoàn chỉnh        │
│ Source PDF, page 4              │ Committed output for page 4     │
└─────────────────────────────────┴─────────────────────────────────┘
```

The desktop layout uses two panes with a shared source-page selector. Place the export and delete actions in the header, with availability and adjacent explanations as specified in the state matrix. At narrow widths, use **PDF gốc** and **Bản dịch** tabs for the same selected page. Keep page controls and job status accessible in both layouts. Keep reading order and focus order consistent. Treat the labels shown here as proposed Vietnamese UI copy.

## State and action matrix

Derive display and action availability from the latest server response. Keep translation, progress connection, and export states independent. Map API error codes to actionable labels and use safe structured details for source locations.

| Condition | User feedback | Available action |
| --- | --- | --- |
| Invalid, unreadable, encrypted, or oversized upload | Put the reason beside the picker. Identify password protection or the configured size limit when known. A rejected upload creates no dashboard entry. | Choose another file. For a temporary storage failure, allow resubmission. |
| Model readiness is loading, missing, incompatible, or unavailable | Show **Đang kiểm tra mô hình**, a setup instruction for missing or incompatible assets, or an availability error as appropriate. | Keep Start unavailable until `READY`. Offer **Kiểm tra lại** after setup or a failed readiness request. |
| Valid document, no job, model `READY` | Show the original PDF and indicate that translation can start. | Enable **Bắt đầu dịch**. Disable it while the start request is pending. If a job already exists, display the job returned by the server. |
| `QUEUED`, `ANALYZING`, `EXTRACTING`, `TRANSLATING`, or `VALIDATING` | Show **Đang chờ**, **Đang phân tích**, **Đang trích xuất**, **Đang dịch**, or **Đang kiểm tra bản dịch**. Show committed page counts for extraction and segment counts for translation when available. Label any visible partial output **Bản dịch chưa hoàn chỉnh**. | Inspect the source and any committed output. Keep Export and Delete unavailable while work is active and show the reason near the relevant action. |
| Progress stream interrupted | Show **Đang kết nối lại** beside the last known stage and counts. Preserve the visible snapshot while reconnecting or refreshing it. | Continue reviewing committed output. Reconcile with the latest persisted snapshot after recovery or reload. |
| Translation `FAILED` | Show a readable reason and source page or segment when supplied. Keep committed output visible with the incomplete label. If no translated content was committed, explain the failure in the preview. | Inspect the source and available output. Keep Export unavailable. |
| Translation `COMPLETED` | Show **Dịch hoàn tất** and the complete preview. | Enable **Xuất PDF** when no export exists. |
| Export `QUEUED` or `RUNNING` | Show **Đang chờ xuất PDF** or **Đang tạo PDF**. The translation remains complete. | Poll the export record. Keep export submission, download, and deletion unavailable while generation is active. |
| Export `FAILED` | Show the export failure near its action. The complete translation stays visible. | Enable **Tạo lại PDF**. |
| Export `COMPLETED` | Show that the file is ready. | Enable **Tải PDF xuống**. |
| User requests deletion | Confirm that the local source, translation, and export will be removed. Show an in-progress action while the request runs. | Offer **Hủy** and **Xóa tài liệu**. On success, return to Dashboard from the workspace or refresh the Dashboard list. |
| Delete returns `DOCUMENT_BUSY` or `STORAGE_UNAVAILABLE` | For busy work, explain that deletion is available once processing stops. For cleanup failure, explain that deletion is unfinished. | Refresh busy status. Allow the user to retry cleanup after a brief failure message. |

For an unknown progress total, show an indeterminate indicator and the current stage. Show a percentage only for a stage with a meaningful known total. Reconcile SSE snapshots by revision and close the subscription at a terminal state or on navigation away. On reload, resolve the document and its job from persisted state. See the [job lifecycle contract](MVP_API_CONTRACT.md#job-lifecycle-and-progress).

The dashboard summary identifies the translation job and its status. The current API contract returns an export ID when an export is requested and provides lookup by that ID. Export discovery by document on a fresh workspace load is open for P2-01D. Resolve how the UI recovers export status and download availability after reopening a document. Handle `DOCUMENT_BUSY` on the server response whenever the current surface cannot establish export activity.

## Source-page review

- Label the original viewer **PDF gốc** and the translated pane **Bản dịch tiếng Việt**. Use a one-based source page number in both panes and keep it unchanged when switching tabs. When the selected page changes, show its loading state until its data arrives.
- Display committed segments in source order. Fetch more segments with the page cursor when needed. Keep code and reliably extracted formulas legible, and preserve whitespace for code blocks. Allow horizontal scrolling inside a long code block.
- Distinguish **Trang trắng**, **Trang chưa được xử lý**, and **Trang chưa được hỗ trợ**. Indicate failed segments beside their source location. If a failed protected segment falls back to source text, label it as source text. Display segments marked `PRESERVED` verbatim as valid output.
- Keep preview loading, load errors, and document processing independent. A pane load error offers a local reload action. Bound PDF page rendering and load only the source pages and translated segments required for review.

## Visual and interaction conventions

- Build buttons, file controls, alerts, tabs, tables, and dialogs with Tailwind and shadcn/ui. Use neutral surfaces and a blue or indigo accent for primary actions. Apply shared typography and spacing tokens, with a local font that renders Vietnamese diacritics clearly.
- Give status a readable text label. Use color and icons as supporting cues. Provide accessible names for icon-only controls and clear keyboard focus. Allow keyboard access to file selection, navigation, tabs, and confirmation dialogs. Move focus into dialogs and restore it to the trigger when feasible.
- Keep validation messages beside the affected control and explain the next action. Announce meaningful stage, error, and completion changes through an accessible status region. Keep routine count updates from interrupting reading.
- Test narrow layouts with a long filename and Vietnamese status copy. Keep primary actions and page controls reachable, allow individual panes to scroll as appropriate, and prevent page-wide horizontal overflow.

## Design and QA review

| Review | Evidence to capture |
| --- | --- |
| AC-01 to AC-03 | Accepted upload opens its source preview, duplicate start resolves to one job, invalid uploads show specific feedback, and missing model assets explain how to proceed with Start unavailable. |
| AC-04 | Disconnect and reload during a job. The UI recovers the latest stage and counts, with connection status distinct from job status. |
| AC-05 and AC-06 | Show blank, unsupported, and failed content at source locations. Review committed incomplete output and verify that export is blocked. Confirm page selection carries across narrow-layout tabs. |
| AC-07 and AC-08 | Verify completed download, export retry, deletion confirmation, active-work feedback, and cleanup retry. Check that the translated preview stays complete after an export failure. |
| AC-09 | Exercise the browser flow with explicit local setup and external networking disconnected. Verify that fonts and viewer assets remain available and Vietnamese output is legible. |

The wireframe and state matrix are ready for design review when the desktop and narrow workspace layouts, critical messages, and primary actions can be traced to the applicable scenarios above. Record browser results in the project handoff when the application is available.
