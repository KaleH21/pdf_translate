# Incremental PDF processing

**Status** Accepted for the baseline design.

## Context

Native and scanned PDFs need different extraction paths and original-layout reconstruction can fail.

## Decision

Use page-based extraction, selective OCR, and structured page and block records. Ship reflowed export first.

Phase 2 uses pdfplumber for positioned text and native PDF metadata, PDF.js canvas rendering for original-page preview, and ReportLab for the reflowed PDF. Run each extraction or upload inspection in a subprocess with a deadline and a monitored memory limit. The official PDF.js worker and its viewer assets are served locally. The canvas preview does not instantiate the PDF scripting, annotation, or form layers.

Phase 4 uses pdfplumber geometry for clear column gutters and ruled cells. It runs native Tesseract or its Node WebAssembly port on PDFium-rendered regions with insufficient native text. Pillow handles grayscale and autocontrast preprocessing. ReportLab positions translated content on a fresh canvas, retains eligible source image crops, and reflows pages when geometry or minimum type sizes cannot be respected. See [advanced PDF processing](../ADVANCED_PDF.md).

## Alternatives considered

Whole-document processing raises peak memory. Layout-first export makes a usable first release depend on complex reconstruction.

PyMuPDF offers a single native library for extraction and rendering. Its AGPL or commercial license requires a distribution decision before adoption. pdfplumber exposes the glyph positions and font metadata needed by the MVP under a permissive license. Benchmark alternative parsers with the later large-document fixtures.

## Consequences

Test reading order, malformed inputs, and Vietnamese font rendering. Retain stable source locations.
