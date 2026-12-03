"""Render aligned bilingual and geometry-based PDFs with per-page fallback."""

import subprocess
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from docutranslate.contracts import Problem
from docutranslate.ocr import crop_box, rendered_page
from docutranslate.pdf_layout import BBox, overlap
from docutranslate.pdf_output import (
    HEIGHT,
    MARGIN,
    MAX_OUTPUT_BYTES,
    MAX_OUTPUT_PAGES,
    WIDTH,
    ExportError,
    Figure,
    draw_line,
    make_pdf,
    register_fonts,
    wrap,
)
from docutranslate.settings import Settings

IMAGE_BUDGET = 24 * 1024 * 1024
MAX_PLAN_ITEMS = 600
MIN_FONT = 8
Note = Callable[[int, str], None]


@dataclass(frozen=True)
class TranslatedBlock:
    id: str
    kind: str
    source: str
    target: str
    bbox: BBox | None


@dataclass(frozen=True)
class ExportPage:
    number: int
    status: str
    blocks: list[TranslatedBlock]
    layout: dict


class FigureLoader:
    def __init__(self, settings: Settings, source: Path, note: Note):
        self.settings = settings
        self.source = source
        self.note = note
        self.bytes = 0

    def read(self, page: ExportPage) -> list[Figure]:
        entries = page.layout.get("figures", [])
        if not entries:
            return []
        figures = []
        try:
            with rendered_page(
                self.source,
                page.number,
                self.settings,
                150,
                self.settings.parse_seconds,
            ) as (image, _):
                bounds = page.layout["bounds"]
                expected = (bounds[2] - bounds[0]) / (bounds[3] - bounds[1])
                if abs(image.width / image.height / expected - 1) > 0.025:
                    self.note(page.number, "IMAGE_GEOMETRY")
                    return []
                for entry in entries:
                    bbox = tuple(entry["bbox"])
                    pad = 1 if entry["role"] == "formula" else 0
                    crop = crop_box(
                        image,
                        (
                            bbox[0] - pad,
                            bbox[1] - pad,
                            bbox[2] + pad,
                            bbox[3] + pad,
                        ),
                        bounds,
                    )
                    if crop[2] <= crop[0] or crop[3] <= crop[1]:
                        self.note(page.number, "IMAGE_GEOMETRY")
                        continue
                    with image.crop(crop) as picture, BytesIO() as buffer:
                        picture.thumbnail((1600, 1600))
                        if entry["role"] == "formula":
                            picture.save(buffer, format="PNG", optimize=True)
                        else:
                            picture.save(buffer, format="JPEG", quality=84)
                        data = buffer.getvalue()
                        if self.bytes + len(data) > IMAGE_BUDGET:
                            self.note(page.number, "IMAGE_LIMIT")
                            continue
                        self.bytes += len(data)
                        figures.append(
                            Figure(
                                data, picture.width, picture.height, bbox, entry["role"]
                            )
                        )
        except (OSError, subprocess.SubprocessError, ValueError, Problem):
            self.note(page.number, "IMAGE_RENDER_FAILED")
        return figures


def reflow_items(
    page: ExportPage,
    figures: list[Figure],
    *,
    bilingual: bool = False,
) -> Iterator[tuple[str, str | Figure]]:
    table_cells = {tuple(cell["bbox"]): cell for cell in page.layout.get("tables", [])}
    formula_figures = {
        figure.bbox: figure for figure in figures if figure.role == "formula"
    }
    for position, block in enumerate(page.blocks, start=1):
        if block.bbox in table_cells:
            cell = table_cells[block.bbox]
            yield (
                "caption",
                f"Bảng {cell['table']} · hàng {cell['row']} · cột {cell['column']}",
            )
        if bilingual:
            yield "caption", f"Khối {position} · Tiếng Anh"
            yield block.kind, block.source
            yield "caption", f"Khối {position} · Tiếng Việt"
        yield block.kind, block.target
        if block.bbox in formula_figures:
            yield "figure", formula_figures.pop(block.bbox)
    for figure in figures:
        if figure.role != "formula" or figure.bbox in formula_figures:
            yield "figure", figure


@dataclass(frozen=True)
class Placement:
    box: BBox
    lines: tuple[str, ...] = ()
    font: str = "NotoSans"
    size: int = 10
    table: bool = False
    figure: Figure | None = None


def _page_plan(
    page: ExportPage, images: list[Figure]
) -> tuple[tuple[float, float], list[Placement]]:
    if page.status == "BLANK":
        return (WIDTH, HEIGHT), []
    if "bounds" not in page.layout or page.layout.get("rotation"):
        raise ExportError("Unsupported page geometry")
    x, y, right, bottom = page.layout["bounds"]
    width, height = right - x, bottom - y
    if not (100 <= width <= 1600 and 100 <= height <= 1600):
        raise ExportError("Unsupported page dimensions")
    if len(page.blocks) + len(images) > MAX_PLAN_ITEMS:
        raise ExportError("Page has too many layout items")
    plan = [Placement(image.bbox, figure=image) for image in images]
    formulae = {figure.bbox for figure in images if figure.role == "formula"}
    cells = {tuple(cell["bbox"]) for cell in page.layout.get("tables", [])}
    occupied_cells = set()
    for block in page.blocks:
        box = block.bbox
        if box in formulae:
            continue
        if box is None:
            raise ExportError("Missing block bounds")
        left, top, right, bottom = box
        is_table = box in cells
        if is_table:
            occupied_cells.add(box)
        font = "NotoSansMono" if block.kind == "code" else "NotoSans"
        nominal = 15 if block.kind == "heading" else 11
        # Glyph bounds can be slightly tighter than a legible line height.
        physical_height = bottom - top
        for size in range(nominal, MIN_FONT - 1, -1):
            available = right - left - (6 if is_table else 0)
            if available < size:
                continue
            lines = tuple(
                wrap(
                    block.target,
                    font,
                    size,
                    verbatim=block.kind in ("code", "formula"),
                    available=available,
                )
            )
            needed = size + (len(lines) - 1) * (size + 2) + (4 if is_table else 0)
            if needed <= (physical_height if is_table else physical_height + 2):
                extent = (
                    box
                    if is_table
                    else (left, top, right, top + max(needed, physical_height))
                )
                plan.append(Placement(extent, lines, font, size, is_table))
                break
        else:
            raise ExportError("Translated text would overflow its source block")
    plan.extend(Placement(cell, table=True) for cell in cells - occupied_cells)
    bounds = (x, y, x + width, y + height)
    for index, item in enumerate(plan):
        left, top, right, bottom = item.box
        if not (
            bounds[0] <= left < right <= bounds[2] + 0.5
            and bounds[1] <= top < bottom <= bounds[3] + 0.5
        ):
            raise ExportError("Layout item would exceed the page")
        if any(overlap(item.box, other.box) > 3 for other in plan[:index]):
            raise ExportError("Layout items would overlap")
    return (width, height), plan


def _draw_plan(
    pdf: Canvas,
    page: ExportPage,
    dimensions: tuple[float, float],
    plan: list[Placement],
) -> None:
    width, height = dimensions
    x, y = page.layout.get("bounds", (0, 0, 0, 0))[:2]
    pdf.setPageSize((width, height + 24))
    draw_line(pdf, f"Trang gốc {page.number}", "NotoSans", 9, 16, height + 8)
    if page.status == "BLANK":
        draw_line(pdf, "Trang trắng", "NotoSans", 11, 16, height - 24)
    for placement in plan:
        left, top, right, bottom = placement.box
        px, py = left - x, height - (bottom - y)
        if placement.figure:
            pdf.drawImage(placement.figure.reader(), px, py, right - left, bottom - top)
        if placement.table:
            pdf.setLineWidth(0.45)
            pdf.rect(px, py, right - left, bottom - top)
        baseline = height - (top - y) - placement.size - (2 if placement.table else 0)
        for text in placement.lines:
            draw_line(
                pdf,
                text,
                placement.font,
                placement.size,
                px + (3 if placement.table else 0),
                baseline,
            )
            baseline -= placement.size + 2


def _fallback(
    pdf: Canvas,
    page: ExportPage,
    images: list[Figure],
    finish: Callable[[], None],
) -> None:
    y = HEIGHT - MARGIN

    def heading(continued: bool = False) -> None:
        nonlocal y
        pdf.setPageSize((WIDTH, HEIGHT))
        label = " (tiếp theo)" if continued else ""
        draw_line(pdf, f"Trang gốc {page.number}{label}", "NotoSans", 12, MARGIN, y)
        y -= 20
        draw_line(pdf, "Bố cục đã được dàn lại", "NotoSans", 9, MARGIN, y)
        y -= 21

    heading()
    for kind, item in reflow_items(page, images):
        if isinstance(item, Figure):
            scale = min((WIDTH - 2 * MARGIN) / item.width, 330 / item.height, 1)
            if y - item.height * scale < MARGIN:
                finish()
                y = HEIGHT - MARGIN
                heading(True)
            pdf.drawImage(
                item.reader(),
                MARGIN,
                y - item.height * scale,
                item.width * scale,
                item.height * scale,
            )
            y -= item.height * scale + 10
            continue
        code = kind == "code"
        font = "NotoSansMono" if code else "NotoSans"
        for line in wrap(item, font, 10, verbatim=code or kind == "formula"):
            if y < MARGIN:
                finish()
                y = HEIGHT - MARGIN
                heading(True)
            draw_line(pdf, line, font, 10, MARGIN, y)
            y -= 15
        y -= 4


def make_layout_pdf(
    output: Path, pages: Iterable[ExportPage], figures: FigureLoader, note: Note
) -> None:
    register_fonts()
    pdf = Canvas(str(output), pageCompression=1)
    pdf.setTitle("DocuTranslate - Bố cục gần bản gốc")
    page_count = 0

    def finish() -> None:
        nonlocal page_count
        page_count += 1
        if page_count > MAX_OUTPUT_PAGES:
            raise ExportError("PDF page limit exceeded")
        pdf.showPage()

    for page in pages:
        images = figures.read(page)
        try:
            dimensions, plan = _page_plan(page, images)
        except ExportError as error:
            message = str(error)
            code = (
                "LAYOUT_OVERFLOW"
                if "overflow" in message
                else "LAYOUT_OVERLAP"
                if "overlap" in message
                else "LAYOUT_FALLBACK"
            )
            note(page.number, code)
            _fallback(pdf, page, images, finish)
        else:
            _draw_plan(pdf, page, dimensions, plan)
        finish()
    pdf.save()
    if output.stat().st_size > MAX_OUTPUT_BYTES:
        raise ExportError("PDF byte limit exceeded")


def make_bilingual_pdf(
    output: Path, pages: Iterable[ExportPage], figures: FigureLoader
) -> None:
    make_pdf(
        output,
        (
            (
                page.number,
                page.status,
                reflow_items(page, figures.read(page), bilingual=True),
            )
            for page in pages
        ),
    )
