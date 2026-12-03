import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from io import BytesIO
from itertools import groupby
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from docutranslate.storage import REPO_ROOT

FONT_ROOT = REPO_ROOT / "resources" / "fonts"
MARGIN = 48
WIDTH, HEIGHT = A4
MAX_OUTPUT_PAGES = 1500
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
FONTS = ("NotoSans", "NotoSansMono", "NotoSansMath")


class ExportError(Exception):
    pass


@dataclass(frozen=True)
class Figure:
    data: bytes
    width: int
    height: int
    bbox: tuple[float, float, float, float]
    role: str

    def reader(self) -> ImageReader:
        return ImageReader(BytesIO(self.data))


def font_runs(text: str, preferred: str) -> Iterator[tuple[str, str]]:
    names = (preferred, *(font for font in FONTS if font != preferred))
    coverage = [(name, pdfmetrics.getFont(name).face.charWidths) for name in names]

    def choose(character: str) -> str:
        for name, glyphs in coverage:
            if ord(character) in glyphs:
                return name
        raise ExportError("The local fonts cannot render a required glyph")

    for font, characters in groupby(text, choose):
        yield font, "".join(characters)


def line_width(text: str, preferred: str, size: int) -> float:
    return sum(
        pdfmetrics.stringWidth(value, font, size)
        for font, value in font_runs(text, preferred)
    )


def wrap(
    text: str,
    font: str,
    size: int,
    *,
    verbatim: bool,
    available: float = WIDTH - 2 * MARGIN,
) -> Iterator[str]:
    for paragraph in text.expandtabs(4).split("\n"):
        if not verbatim:
            paragraph = re.sub(r"\s+", " ", paragraph).strip()
        if not paragraph:
            yield ""
            continue
        remaining = paragraph
        while remaining:
            if line_width(remaining, font, size) <= available:
                yield remaining
                break
            low, high = 1, len(remaining)
            while low < high:
                middle = (low + high + 1) // 2
                if line_width(remaining[:middle], font, size) <= available:
                    low = middle
                else:
                    high = middle - 1
            boundary = remaining.rfind(" ", 0, low + 1) if not verbatim else -1
            if boundary > 0:
                yield remaining[:boundary]
                remaining = remaining[boundary + 1 :].lstrip()
            else:
                yield remaining[:low]
                remaining = remaining[low:]


def register_fonts() -> None:
    for font in FONTS:
        if font not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(
                TTFont(font, str(FONT_ROOT / f"{font}-Regular.ttf"))
            )


def draw_line(pdf: Canvas, text: str, font: str, size: int, x: float, y: float) -> None:
    line = pdf.beginText(x, y)
    for name, part in font_runs(text, font):
        line.setFont(name, size)
        line.textOut(part)
    pdf.drawText(line)


def make_pdf(
    output: Path,
    source_pages: Iterable[tuple[int, str, Iterable[tuple[str, str | Figure]]]],
) -> None:
    register_fonts()
    pdf = Canvas(str(output), pagesize=A4, pageCompression=1)
    pdf.setTitle("DocuTranslate - Bản dịch tiếng Việt")
    y = HEIGHT - MARGIN
    written_pages = 0
    current_source = 0

    def finish_page() -> None:
        nonlocal y, written_pages
        written_pages += 1
        if written_pages > MAX_OUTPUT_PAGES:
            raise ExportError("PDF page limit exceeded")
        pdf.setFont("NotoSans", 9)
        pdf.drawString(MARGIN, MARGIN - 18, f"DocuTranslate  ·  {written_pages}")
        pdf.showPage()
        y = HEIGHT - MARGIN

    def write_line(value: str, font: str, size: int) -> None:
        nonlocal y
        if y < MARGIN:
            finish_page()
            write_line(f"Trang gốc {current_source} (tiếp theo)", "NotoSans", 10)
        draw_line(pdf, value, font, size, MARGIN, y)
        y -= size + 5

    for number, status, content in source_pages:
        if current_source:
            finish_page()
        current_source = number
        write_line(f"Trang gốc {number}", "NotoSans", 12)
        y -= 10
        if status == "BLANK":
            write_line("Trang trắng", "NotoSans", 10)
        for kind, value in content:
            if isinstance(value, Figure):
                scale = min((WIDTH - 2 * MARGIN) / value.width, 330 / value.height, 1)
                height = value.height * scale
                if y - height < MARGIN:
                    finish_page()
                    write_line(
                        f"Trang gốc {current_source} (tiếp theo)", "NotoSans", 10
                    )
                pdf.drawImage(
                    value.reader(), MARGIN, y - height, value.width * scale, height
                )
                y -= height + 8
                continue
            code = kind == "code"
            verbatim = code or kind == "formula"
            font = "NotoSansMono" if code else "NotoSans"
            size = 13 if kind == "heading" else 10 if code else 11
            if not verbatim:
                value = value.replace("\t", " ")
            for line in wrap(value, font, size, verbatim=verbatim):
                write_line(line, font, size)
            y -= 6

    finish_page()
    pdf.save()
    if output.stat().st_size > MAX_OUTPUT_BYTES:
        raise ExportError("PDF byte limit exceeded")
