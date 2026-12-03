"""Render a bounded, inert bitmap in a short-lived child process."""

import math
import sys
from contextlib import closing
from pathlib import Path

import pypdfium2 as pdfium

MAX_PIXELS = 8_000_000
MAX_AXIS = 5000


def render(path: Path, number: int, output: Path, dpi: int) -> None:
    with pdfium.PdfDocument(path) as document, closing(document[number - 1]) as page:
        width, height = page.get_size()
        if not 0 < width < 14_400 or not 0 < height < 14_400:
            raise ValueError("Invalid page geometry")
        scale = min(
            dpi / 72,
            math.sqrt(MAX_PIXELS / width / height),
            MAX_AXIS / max(width, height),
        )
        with closing(
            page.render(scale=scale, may_draw_forms=False, draw_annots=False)
        ) as bitmap:
            bitmap.to_pil().convert("RGB").save(output, format="PNG")


if __name__ == "__main__":
    path, number, output, dpi = sys.argv[1:]
    render(Path(path), int(number), Path(output), int(dpi))
