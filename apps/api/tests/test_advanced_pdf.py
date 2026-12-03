import os
from contextlib import closing
from dataclasses import replace
from io import BytesIO

import pdfplumber
import pypdfium2
import pytest
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from docutranslate.ocr import ocr_status
from docutranslate.pdf_input import parse_pdf
from docutranslate.settings import Settings
from docutranslate.storage import REPO_ROOT
from docutranslate.worker import process_one
from tests.pdf_fixtures import FixtureProvider
from tests.test_pdf_mvp import browser, start, upload


def mixed_pdf() -> bytes:
    output = BytesIO()
    document = Canvas(output, pagesize=(612, 792))
    document.setFont("Helvetica", 14)
    document.drawString(55, 730, "The system measures voltage and current.")
    document.showPage()
    with Image.new("RGB", (1000, 1300), "white") as scan:
        font = ImageFont.truetype(
            str(REPO_ROOT / "resources/fonts/NotoSans-Regular.ttf"), 46
        )
        draw = ImageDraw.Draw(scan)
        for index, line in enumerate(
            (
                "Electrical measurements",
                "The voltage is 12.50 V.",
                "The current is measured separately.",
                "The results are recorded.",
            )
        ):
            draw.text((65, 170 + index * 96), line, font=font, fill="black")
        document.drawImage(ImageReader(scan), 0, 0, width=612, height=792)
        document.showPage()
    document.showPage()
    document.save()
    return output.getvalue()


def columns_pdf() -> bytes:
    output = BytesIO()
    document = Canvas(output, pagesize=(612, 792))
    document.setFont("Helvetica", 13)
    for line in range(5):
        y = 730 - line * 25
        document.drawString(38, y, f"West column entry number {line + 1}.")
        document.drawString(337, y, f"East column entry number {line + 1}.")
    x0, x1, x2 = 50, 300, 548
    for x in (x0, x1, x2):
        document.line(x, 435, x, 555)
    for y in (435, 495, 555):
        document.line(x0, y, x2, y)
    for x, y, text in (
        (65, 525, "Quantity"),
        (315, 525, "Result"),
        (65, 465, "Voltage"),
        (315, 465, "12.50 V"),
    ):
        document.drawString(x, y, text)
    with Image.new("RGB", (180, 90), "#083ca0") as image:
        document.drawImage(ImageReader(image), 70, 210, width=180, height=90)
        document.drawString(70, 175, "E = m * c^2")
        document.showPage()
    document.save()
    return output.getvalue()


class ShortProvider(FixtureProvider):
    def translate_batch(self, segments):
        import re

        return ["Mẫu " + " ".join(re.findall(r"XQ[1-9]\d*", item)) for item in segments]


class OverflowProvider(FixtureProvider):
    def translate_batch(self, segments):
        return [
            f"{translated} " + " ".join(["nội dung bổ sung"] * 16)
            for translated in super().translate_batch(segments)
        ]


def translate(client, body: bytes, settings, engine, provider=FixtureProvider):
    accepted = upload(client, body)
    assert accepted.status_code == 201, accepted.text
    identifier = accepted.json()["id"]
    started = start(client, identifier).json()
    assert process_one(engine, settings, provider)
    snapshot = client.get(f"/api/v1/jobs/{started['id']}").json()
    assert snapshot["status"] == "COMPLETED", snapshot
    return identifier


def render_exports(client, settings, engine, identifier):
    route = f"/api/v1/documents/{identifier}/exports"
    entries = {}
    for format in ("reflow", "layout", "bilingual"):
        request = client.post(route, params={"format": format})
        assert request.status_code == 202, request.text
        export_id = request.json()["id"]
        assert client.post(route, params={"format": format}).json()["id"] == export_id
        assert process_one(engine, settings, FixtureProvider)
        status = client.get(f"/api/v1/exports/{export_id}").json()
        assert status["format"] == format and status["status"] == "COMPLETED", status
        response = client.get(f"/api/v1/exports/{export_id}/download")
        assert response.status_code == 200
        entries[format] = status, response.content
    assert len({record["id"] for record in client.get(route).json()}) == 3
    return entries


def text_of(pdf: bytes) -> str:
    with pdfplumber.open(BytesIO(pdf)) as parsed:
        return "\n".join(page.extract_text() for page in parsed.pages)


def test_mixed_pdf_invokes_ocr_only_for_the_scan_and_persists_quality(
    environment, monkeypatch
):
    settings, engine = environment
    client = browser(settings)
    calls = []

    def fake_recognize(_, number, _settings, layout):
        calls.append(number)
        assert layout["ocr_regions"]
        return {
            "blocks": [
                {
                    "kind": "paragraph",
                    "text": "The voltage is 12.50 V.",
                    "bbox": [55, 110, 360, 126],
                }
            ],
            "warnings": ["OCR_LOW_CONFIDENCE"],
            "confidence": 62.0,
        }

    monkeypatch.setattr("docutranslate.translation.pipeline.recognize", fake_recognize)
    identifier = translate(client, mixed_pdf(), settings, engine)
    resource = f"/api/v1/documents/{identifier}"
    assert calls == [2]
    reports = client.get(f"{resource}/pages").json()["items"]
    assert [page["method"] for page in reports] == ["NATIVE", "OCR", "BLANK"]
    assert reports[1]["confidence"] == 62
    assert reports[1]["warnings"] == ["OCR_LOW_CONFIDENCE"]
    assert (
        "12.50 V"
        in client.get(f"{resource}/segments?page_number=2").json()["items"][0][
            "translated_text"
        ]
    )
    assert not process_one(engine, settings, FixtureProvider)
    assert calls == [2]


def test_columns_table_and_figure_are_retained_and_exports_keep_alignment(
    environment, tmp_path
):
    settings, engine = environment
    fixture = columns_pdf()
    source = tmp_path / "complex.pdf"
    source.write_bytes(fixture)
    extraction = parse_pdf(source, settings, 1)
    assert extraction["layout"]["gutter"] is not None
    ordered = [block["text"] for block in extraction["blocks"]]
    assert ordered.index("West column entry number 5.") < ordered.index(
        "East column entry number 1."
    )
    assert [
        block["text"] for block in extraction["blocks"] if block["kind"] == "table_cell"
    ] == [
        "Quantity",
        "Result",
        "Voltage",
        "12.50 V",
    ]
    assert {figure["role"] for figure in extraction["layout"]["figures"]} == {
        "image",
        "formula",
    }
    client = browser(settings)
    identifier = translate(client, fixture, settings, engine, ShortProvider)
    records = render_exports(client, settings, engine, identifier)
    bilingual = text_of(records["bilingual"][1])
    assert "Khối 1 · Tiếng Anh" in bilingual and "Khối 1 · Tiếng Việt" in bilingual
    assert "West column entry number 1." in bilingual
    with pdfplumber.open(BytesIO(records["reflow"][1])) as reflow:
        assert sum(len(page.images) for page in reflow.pages) >= 2
        assert "E = m * c^2" in "\n".join(page.extract_text() for page in reflow.pages)
    assert not records["layout"][0]["notes"]
    output = records["layout"][1]
    with pypdfium2.PdfDocument(output) as pdf, closing(pdf[0]) as first:
        assert first.get_size() == (612.0, 816.0)
    assert client.delete(f"/api/v1/documents/{identifier}").status_code == 204
    assert not list(settings.paths.exports.glob("*.pdf"))


def test_layout_overflow_reflows_and_segment_edits_invalidate_all_variants(environment):
    settings, engine = environment
    client = browser(settings)
    identifier = translate(client, columns_pdf(), settings, engine, OverflowProvider)
    exports = render_exports(client, settings, engine, identifier)
    record, output = exports["layout"]
    assert {"page_number": 1, "code": "LAYOUT_OVERFLOW"} in record["notes"]
    assert "Bố cục đã được dàn lại" in text_of(output)
    for export, _ in exports.values():
        assert client.get(f"/api/v1/exports/{export['id']}/download").status_code == 200
    resource = f"/api/v1/documents/{identifier}"
    segment = client.get(f"{resource}/segments?page_number=1").json()["items"][0]
    edit = client.patch(
        f"{resource}/segments/{segment['id']}",
        json={
            "revision": 0,
            "translated_text": "Dòng số 1 ở cột trái.",
        },
    )
    assert edit.status_code == 200, edit.text
    for export, _ in exports.values():
        path = f"/api/v1/exports/{export['id']}"
        assert client.get(path).json()["failure"]["code"] == "EXPORT_STALE"
        assert client.get(f"{path}/download").status_code == 409


@pytest.mark.skipif(
    not os.getenv("DOCUTRANSLATE_REAL_OCR"), reason="requires prepared Tesseract"
)
def test_real_ocr_with_local_model(environment, monkeypatch):
    from docutranslate.translation.local_model import load_model

    settings, engine = environment
    prepared = Settings.from_environment()
    settings = replace(
        settings,
        ocr_enabled=True,
        ocr_backend=prepared.ocr_backend,
        tesseract_path=prepared.tesseract_path,
        tessdata_dir=prepared.tessdata_dir,
    )
    monkeypatch.setenv(
        "DOCUTRANSLATE_MODEL_DIR", str(REPO_ROOT / "data/models/opus-mt-en-vi")
    )
    assert ocr_status(settings)["status"] == "READY"
    client = browser(settings)
    identifier = translate(
        client, mixed_pdf(), settings, engine, lambda: load_model(settings)
    )
    path = f"/api/v1/documents/{identifier}"
    page = client.get(f"{path}/pages/2").json()
    assert page["method"] == "OCR" and page["confidence"] >= 70, page
    source = client.get(f"{path}/segments?page_number=2").json()["items"]
    assert any(
        "12.50 V" in item["source_text"] and "12.50 V" in item["translated_text"]
        for item in source
    )
    record = client.post(f"{path}/exports?format=bilingual").json()
    assert process_one(engine, settings, FixtureProvider)
    pdf = client.get(f"/api/v1/exports/{record['id']}/download")
    assert pdf.status_code == 200
    assert "12.50 V" in text_of(pdf.content)
