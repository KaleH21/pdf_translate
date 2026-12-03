# Advanced PDF processing

Phase 4 adds selective OCR, reading order for clear two-column pages, extraction of ruled tables, image and formula preservation, and three PDF export formats. The original PDF preview remains the reference for checking the result.

## Prepare OCR

Run explicit dependency setup and then install the language packs from the repository root.

```powershell
python scripts/setup.py
python scripts/setup_ocr.py eng
```

Add `vie` if the source pages contain both languages. Set `DOCUTRANSLATE_OCR_LANGUAGES=eng+vie` in the API and worker environments when recognizing mixed-language material. English remains the supported translation source language. The [OCR language manifest](../resources/ocr-language-manifest.json) records the exact upstream revision and SHA-256 for each downloadable pack. The setup script independently verifies every file. OCR runtime uses local language files.

On Windows, auto mode uses the locked Tesseract.js WebAssembly engine when the local language packs and Node are available. On Linux, auto mode prefers a local native Tesseract. Set the backend to `native` or `wasm` to choose explicitly. Native Tesseract can be installed from your operating system's package manager or the [Windows distribution referenced by Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html). Existing Windows installations under `Program Files/Tesseract-OCR` and executable paths on `PATH` are recognized. Check the engine and selected language with `GET /api/v1/ocr/status`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DOCUTRANSLATE_OCR_ENABLED` | `1` | Set to `0` to disable OCR. |
| `DOCUTRANSLATE_OCR_BACKEND` | `auto` | Choose `native`, `wasm`, or automatic selection. |
| `DOCUTRANSLATE_OCR_LANGUAGES` | `eng` | Up to four installed three-letter Tesseract language codes separated by `+`. |
| `DOCUTRANSLATE_OCR_DPI` | `240` | Requested OCR raster resolution. Maximum 400 DPI, 8 million pixels, and 5,000 pixels on either axis. |
| `DOCUTRANSLATE_OCR_SECONDS` | `40` | Deadline for rendering and recognizing a page. Maximum 60 seconds. |
| `DOCUTRANSLATE_OCR_CONFIDENCE` | `75` | Review threshold for average word confidence, on Tesseract's 0–100 scale. |
| `DOCUTRANSLATE_TESSERACT_PATH` | automatic | Optional path to a native Tesseract executable. |
| `DOCUTRANSLATE_TESSDATA_DIR` | `<data>/ocr/tessdata/` | Optional override for local language files. Native installs can use their packaged data directory. |

The worker OCRs full image-only pages and large scan regions without sufficient positioned text. Native searchable pages and genuine blank pages skip OCR. A page checkpoint records extracted blocks, source method, confidence, and warnings together. Restart recovery resumes at the next uncommitted page. At most four regions are recognized per page. Temporary rasters are removed when processing returns. Low confidence is shown beside translated text. Pages with no usable content after recognition remain incomplete.

## Complex pages and exports

Clear two-column pages use left-then-right reading order between spanning blocks. Ruled, rectangular tables with identifiable cells preserve source row and column positions. A complex or merged table can fall back to extracted text. Identifiable native formula blocks retain the extracted formula and a bounded raster crop. Export includes detected native images and formulas when PDFium can map the source geometry. Source PDF pages remain available for comparing ambiguous figures and formulas. Decorative or complex regions inside a full-page scan are outside figure extraction.

Choose a format in the document workspace after translation completes.

| Format | Result |
| --- | --- |
| PDF tiếng Việt | Reflowed Vietnamese PDF with source-page references, identified table cell labels, and retained figures. |
| PDF gần bố cục gốc | Vietnamese text positioned within source bounds with retained figures and table cells. A page switches to readable reflow if placement would overlap, overflow, use text smaller than 8 pt, or require unsupported geometry. The workspace and the affected output page report the fallback. |
| PDF song ngữ Anh–Việt | English and Vietnamese blocks paired in source order under matching labels, with source-page references and figures. |

Figures have a cumulative 24 MiB encoded budget per export. An export that cannot retain a figure records a page-level note. Each format has a persistent, independently retryable export record. Editing a translation invalidates all rendered variants. The API keeps compatibility with reflowed PDFs created before Phase 4.

`POST /api/v1/documents/{id}/exports?format=reflow|layout|bilingual` requests a format. Omitting the format selects reflow. `GET /api/v1/documents/{id}/exports` lists records with any page-level export notes. The existing export download URL accepts IDs for all three formats. Page records expose extraction method, OCR confidence, warnings, column count, and detected table count.

## Verify locally

Routine API tests use a simulated OCR engine and generated PDFs. To run the separate actual OCR and local translation test on Windows, prepare the OCR data and the translation model, then run these commands from `apps/api`.

```powershell
$env:DOCUTRANSLATE_REAL_OCR = '1'
$env:DOCUTRANSLATE_OCR_BACKEND = 'wasm'
$env:DOCUTRANSLATE_TESSDATA_DIR = (Resolve-Path ../../data/ocr/tessdata).Path
uv run --offline --locked --no-sync pytest tests/test_advanced_pdf.py -k real_ocr
Remove-Item Env:DOCUTRANSLATE_REAL_OCR, Env:DOCUTRANSLATE_OCR_BACKEND, Env:DOCUTRANSLATE_TESSDATA_DIR
```
