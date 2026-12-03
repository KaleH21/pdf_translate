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
from pdfplumber.utils.exceptions import PdfminerException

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


def extract(page, max_chars: int) -> dict:
    chars = page.chars
    if len(chars) > max_chars or len(page.objects) > 64:
        raise ParseLimit
    if not chars:
        visible = any(
            page.objects.get(kind) for kind in ("image", "curve", "rect", "line")
        )
        return {"status": "UNSUPPORTED" if visible else "BLANK", "blocks": []}

    lines = [
        line
        for line in page.extract_text_lines(x_tolerance=2, y_tolerance=3)
        if line["text"].strip() and line["chars"]
    ]
    if not lines:
        return {"status": "UNSUPPORTED", "blocks": []}
    baseline = median(char["size"] for char in chars)
    groups: list[tuple[str, list[dict]]] = []
    for line in lines:
        kind = _kind(line, baseline)
        if groups and groups[-1][0] == kind and kind in ("code", "paragraph"):
            prior = groups[-1][1][-1]
            gap = line["top"] - prior["bottom"]
            if -2 <= gap <= baseline * 0.8:
                groups[-1][1].append(line)
                continue
        groups.append((kind, [line]))

    blocks = []
    for kind, group in groups:
        left = min(line["x0"] for line in group)
        if kind == "code":
            widths = [
                char["x1"] - char["x0"] for line in group for char in line["chars"]
            ]
            pitch = max(0.1, median(widths))
            if max(line["x1"] - left for line in group) / pitch > max_chars:
                raise ParseLimit
            content = "\n".join(_verbatim_line(line, left, pitch) for line in group)
        else:
            content = " ".join(line["text"] for line in group)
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
    if sum(len(block["text"]) for block in blocks) > max_chars:
        raise ParseLimit

    # Significant image content and replacement glyphs indicate possible content loss.
    has_image = any(
        image["width"] * image["height"] >= page.width * page.height * 0.03
        for image in page.images
    )
    uncertain = has_image or any(
        re.search(r"\(cid:\d+\)|\ufffd", block["text"]) for block in blocks
    )
    return {"status": "UNSUPPORTED" if uncertain else "TEXT", "blocks": blocks}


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
