"""One bounded PDF inspection operation per child process."""

import json
import re
import sys
from itertools import islice
from pathlib import Path
from statistics import median

import pdfplumber
from pdfminer.pdfdocument import PDFEncryptionError
from pdfminer.pdfpage import PDFPage
from pdfplumber.utils import chars_to_textmap
from pdfplumber.utils.exceptions import PdfminerException

from docutranslate.pdf_layout import (
    MAX_FIGURES,
    MAX_LAYOUT_GLYPHS,
    box_area,
    native_tables,
    object_box,
    order_blocks,
    overlap,
    reading_lanes,
)

_MONO = re.compile(r"mono|courier|consolas|typewriter|menlo|inconsolata", re.I)
_FORMULA = re.compile(r"^[\w()[\]., +*/^−–±×÷≤≥∑√∫{}\u0370-\u03ff₀-₉=-]+$")
_LIST = re.compile(r"^(?:[•●▪–-]\s|\d{1,3}[.)]\s)")


class ParseLimit(Exception):
    pass


def _verbatim_line(line: dict, left: float, pitch: float) -> str:
    out = ""
    for char in sorted(line["chars"], key=lambda char: char["x0"]):
        position = max(0, round((char["x0"] - left) / pitch))
        out += " " * max(0, position - len(out)) + char["text"]
    return out.rstrip()


def _kind(line: dict, baseline: float) -> str:
    text = line["text"]
    if all(_MONO.search(char["fontname"]) for char in line["chars"]):
        return "code"
    if (
        len(text) <= 160
        and len(text.split()) <= 16
        and re.search(r"[=≤≥∑∫]", text)
        and _FORMULA.fullmatch(text)
        and not re.search(r"[A-Za-z]{5,}", text)
    ):
        return "formula"
    if _LIST.match(text):
        return "list"
    if max(char["size"] for char in line["chars"]) >= baseline * 1.22:
        return "heading"
    return "paragraph"


def _join_wrapped(lines: list[dict]) -> str:
    text = lines[0]["text"]
    for line in lines[1:]:
        following = line["text"]
        if text.endswith("\u00ad"):
            text = text[:-1] + following
        elif re.search(r"[a-z][-‐]$", text) and re.match(r"[a-z]", following):
            # A visible hyphen may belong to a compound, so retain it.
            text += following
        else:
            text += " " + following
    return text


def _text_blocks(lines: list[dict], baseline: float, bottom: float) -> list[dict]:
    groups: list[tuple[str, list[dict]]] = []
    for line in lines:
        if not line["text"].strip() or not line["chars"]:
            continue
        kind = _kind(line, baseline)
        if line["top"] >= bottom and re.fullmatch(
            r"(?:Page\s+)?\d+(?:\s*(?:/|of)\s*\d+)?", line["text"], re.I
        ):
            kind = "running_footer"
        if groups and groups[-1][0] == kind and kind in ("code", "paragraph"):
            prior = groups[-1][1][-1]
            gap = line["top"] - prior["bottom"]
            if -2 <= gap <= baseline * 0.8:
                groups[-1][1].append(line)
                continue
        groups.append((kind, [line]))

    blocks: list[dict] = []
    for kind, group in groups:
        left = min(line["x0"] for line in group)
        if kind == "code":
            widths = [
                char["x1"] - char["x0"] for line in group for char in line["chars"]
            ]
            pitch = max(0.1, median(widths))
            if max(line["x1"] - left for line in group) / pitch > MAX_LAYOUT_GLYPHS:
                raise ParseLimit
            content = "\n".join(_verbatim_line(line, left, pitch) for line in group)
        else:
            content = _join_wrapped(group)
        blocks.append(
            {
                "kind": kind,
                "text": content,
                "bbox": [
                    left,
                    group[0]["top"],
                    max(line["x1"] for line in group),
                    group[-1]["bottom"],
                ],
            }
        )
    return blocks


def _native_blocks(page, chars: list[dict], gutter: float | None) -> list[dict]:
    if not chars:
        return []
    baseline = median(char["size"] for char in chars)
    lines = chars_to_textmap(
        chars, layout_bbox=page.bbox, x_tolerance=2, y_tolerance=3
    ).extract_text_lines(strip=True, return_chars=True)
    if gutter is None:
        return _text_blocks(lines, baseline, page.bbox[1] + page.height * 0.93)
    left, right, spanning = [], [], []
    for line in lines:
        west = [char for char in line["chars"] if char["x1"] <= gutter]
        east = [char for char in line["chars"] if char["x0"] >= gutter]
        if (
            west
            and east
            and len(west) + len(east) == len(line["chars"])
            and (
                min(char["x0"] for char in east) - max(char["x1"] for char in west)
                >= 16
            )
        ):
            for lane, items in ((left, west), (right, east)):
                lane.extend(
                    chars_to_textmap(
                        items, layout_bbox=page.bbox, x_tolerance=2
                    ).extract_text_lines()
                )
        elif line["x1"] <= gutter:
            left.append(line)
        elif line["x0"] >= gutter:
            right.append(line)
        else:
            spanning.append(line)
    bottom = page.bbox[1] + page.height * 0.93
    return [
        *_text_blocks(left, baseline, bottom),
        *_text_blocks(right, baseline, bottom),
        *_text_blocks(spanning, baseline, bottom),
    ]


def extract(page, max_chars: int) -> dict:
    bounds = page.bbox
    chars = page.chars
    if len(chars) > max_chars or sum(map(len, page.objects.values())) > 2 * max_chars:
        raise ParseLimit
    usable = [
        char for char in chars if not re.search(r"\(cid:\d+\)|\ufffd", char["text"])
    ]
    tables, unstructured = native_tables(page) if usable else ([], False)
    prose = [
        char
        for char in usable
        if not any(
            overlap(object_box(char), bounds) >= box_area(object_box(char)) * 0.5
            for bounds, _ in tables
        )
    ]
    gutter = reading_lanes(prose, page.width, page.bbox[0])
    blocks = _native_blocks(page, prose, gutter)
    figures = []
    regions = []
    warnings = ["TABLE_UNSTRUCTURED"] if unstructured else []
    if len(usable) < len(chars):
        warnings.append("GLYPH_EXTRACTION_LOSS")
    table_meta = []
    for index, (box, cells) in enumerate(tables, start=1):
        members = [
            {
                "kind": "table_cell",
                "text": cell.text.strip(),
                "bbox": list(cell.box),
            }
            for cell in cells
            if cell.text.strip()
        ]
        blocks.append({"kind": "table", "bbox": list(box), "members": members})
        table_meta.extend(
            {
                "table": index,
                "row": cell.row + 1,
                "column": cell.column + 1,
                "bbox": list(cell.box),
            }
            for cell in cells
        )

    for image in page.images:
        box = object_box(image)
        ratio = overlap(box, bounds) / max(1, box_area(bounds))
        if ratio < 0.005:
            continue
        ink = [char for char in usable if overlap(object_box(char), box) > 0]
        searchable = len(ink) >= 35 and (
            max(char["bottom"] for char in ink) - min(char["top"] for char in ink)
            >= 0.18 * (box[3] - box[1])
        )
        if ratio >= 0.45 and not searchable:
            regions.append(list(box))
        elif ratio < 0.75:
            figures.append({"bbox": list(box), "role": "image"})
    visible = any(page.objects.get(kind) for kind in ("image", "curve", "rect", "line"))
    if not usable and visible and not regions:
        regions.append(list(bounds))
    if len(usable) < len(chars) and not regions:
        if not usable:
            regions.append(list(bounds))
        else:
            for char in chars:
                if re.search(r"\(cid:\d+\)|\ufffd", char["text"]):
                    box = object_box(char)
                    regions.append(
                        [
                            max(bounds[0], box[0] - 8),
                            max(bounds[1], box[1] - 5),
                            min(bounds[2], box[2] + 8),
                            min(bounds[3], box[3] + 5),
                        ]
                    )
    for block in blocks:
        if block["kind"] == "formula":
            figures.append({"bbox": block["bbox"], "role": "formula"})
    if len(figures) > MAX_FIGURES:
        warnings.append("FIGURE_LIMIT")
    ordered = []
    for block in order_blocks(blocks, gutter):
        ordered.extend(block["members"] if block["kind"] == "table" else [block])
    if sum(len(block["text"]) for block in ordered) > max_chars:
        raise ParseLimit
    return {
        "status": "TEXT" if ordered else "UNSUPPORTED" if regions or chars else "BLANK",
        "blocks": ordered,
        "layout": {
            "bounds": list(bounds),
            "gutter": gutter,
            "tables": table_meta,
            "figures": figures[:MAX_FIGURES],
            "ocr_regions": regions[:12],
            "warnings": warnings,
            "rotation": page.rotation,
        },
    }


def inspect(path: Path, max_pages: int, page_number: int, max_chars: int) -> dict:
    # Require the file signature, trailer terminator and a real PDF page tree.
    with path.open("rb") as source:
        if not re.match(rb"%PDF-\d\.\d", source.read(8)):
            return {"error": "UNSUPPORTED_MEDIA_TYPE"}
        source.seek(max(0, path.stat().st_size - 4096))
        if not source.read().rstrip(b"\x00\t\r\n\f ").endswith(b"%%EOF"):
            return {"error": "INVALID_PDF"}

    with pdfplumber.open(path, pages=[page_number] if page_number else None) as pdf:
        if pdf.doc.encryption is not None:
            return {"error": "PDF_ENCRYPTED"}
        if "Pages" not in pdf.doc.catalog:
            return {"error": "INVALID_PDF"}
        if not page_number:
            count = sum(1 for _ in islice(PDFPage.create_pages(pdf.doc), max_pages + 1))
            if count > max_pages:
                raise ParseLimit
            return {"page_count": count} if count else {"error": "INVALID_PDF"}
        if not pdf.pages:
            return {"error": "EXTRACTION_FAILED"}
        return extract(pdf.pages[0], max_chars)


def main() -> None:
    path, max_pages, page_number, max_chars = sys.argv[1:]
    try:
        if sys.platform != "win32":
            import resource

            memory = 512 * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        result = inspect(Path(path), int(max_pages), int(page_number), int(max_chars))
    except PDFEncryptionError:
        result = {"error": "PDF_ENCRYPTED"}
    except PdfminerException as error:
        if error.args and isinstance(error.args[0], PDFEncryptionError):
            result = {"error": "PDF_ENCRYPTED"}
        else:
            result = {
                "error": "EXTRACTION_FAILED" if int(page_number) else "INVALID_PDF"
            }
    except (MemoryError, ParseLimit, RecursionError):
        result = {"error": "PROCESSING_LIMIT_EXCEEDED"}
    except Exception:
        result = {"error": "EXTRACTION_FAILED" if int(page_number) else "INVALID_PDF"}
    print(json.dumps(result, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
