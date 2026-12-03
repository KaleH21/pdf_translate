import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps

from docutranslate.contracts import Problem
from docutranslate.pdf_input import _inspect
from docutranslate.settings import Settings
from docutranslate.storage import REPO_ROOT

_LANGUAGES = re.compile(r"[a-z]{3}(?:\+[a-z]{3}){0,3}")
MAX_REGIONS = 4
_TSV_FIELDS = (
    "level",
    "page_num",
    "block_num",
    "par_num",
    "line_num",
    "word_num",
    "left",
    "top",
    "width",
    "height",
    "conf",
    "text",
)


def executable(settings: Settings) -> str | None:
    if not settings.ocr_enabled:
        return None
    local = settings.paths.root / "ocr" / "tesseract"
    paths = [
        local / ("tesseract.exe" if os.name == "nt" else "tesseract"),
        settings.paths.root / "ocr" / "conda" / "Library" / "bin" / "tesseract.exe",
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "Tesseract-OCR"
        / "tesseract.exe",
    ]
    if settings.tesseract_path:
        return shutil.which(settings.tesseract_path)
    return next((str(path) for path in paths if path.is_file()), None) or shutil.which(
        "tesseract"
    )


def language_directory(settings: Settings) -> Path | None:
    if settings.tessdata_dir:
        return Path(settings.tessdata_dir).resolve()
    for directory in ("tessdata", "tesseract/tessdata", "conda/share/tessdata"):
        local = settings.paths.root / "ocr" / directory
        if local.is_dir():
            return local.resolve()
    return None


def _arguments(settings: Settings) -> list[str]:
    directory = language_directory(settings)
    return ["--tessdata-dir", str(directory)] if directory else []


def _wasm_command(settings: Settings) -> list[str] | None:
    node = shutil.which("node")
    directory = language_directory(settings)
    if (
        not node
        or directory is None
        or not (REPO_ROOT / "node_modules/tesseract.js").is_dir()
    ):
        return None
    if any(
        not (directory / f"{code}.traineddata").is_file()
        for code in settings.ocr_languages.split("+")
    ):
        return None
    return [
        node,
        "--max-old-space-size=128",
        str(REPO_ROOT / "scripts/ocr_worker.cjs"),
        str(directory),
        settings.ocr_languages,
    ]


def _backend(settings: Settings) -> tuple[str, list[str]] | None:
    if not settings.ocr_enabled or not _LANGUAGES.fullmatch(settings.ocr_languages):
        return None
    choice = settings.ocr_backend
    if choice not in ("auto", "native", "wasm"):
        return None
    wasm = _wasm_command(settings) if choice != "native" else None
    if wasm and (choice == "wasm" or (os.name == "nt" and not settings.tesseract_path)):
        return "wasm", wasm
    native = executable(settings) if choice != "wasm" else None
    if native:
        return "native", [native]
    if wasm:
        return "wasm", wasm
    return None


def ocr_status(settings: Settings) -> dict:
    backend = _backend(settings)
    status = "DISABLED" if not settings.ocr_enabled else "MISSING"
    name = None
    if backend:
        name, command = backend
        try:
            if name == "wasm":
                _inspect(command, min(settings.ocr_seconds, 5))
                status = "READY"
            else:
                output = _inspect(
                    [*command, "--list-langs", *_arguments(settings)],
                    min(settings.ocr_seconds, 5),
                ).decode("utf-8", errors="replace")
                available = {line.strip() for line in output.splitlines()}
                status = (
                    "READY"
                    if set(settings.ocr_languages.split("+")) <= available
                    else "MISSING_DATA"
                )
        except (OSError, subprocess.SubprocessError, Problem):
            status = "UNAVAILABLE"
    return {"status": status, "language": settings.ocr_languages, "backend": name}


@contextmanager
def rendered_page(
    path: Path, page_number: int, settings: Settings, dpi: int, seconds: int
):
    with TemporaryDirectory(prefix="raster-", dir=settings.paths.temporary) as folder:
        image_path = Path(folder) / "page.png"
        _inspect(
            [
                sys.executable,
                "-m",
                "docutranslate.pdf_raster",
                str(path),
                str(page_number),
                str(image_path),
                str(dpi),
            ],
            seconds,
        )
        with Image.open(image_path) as image:
            image.load()
            yield image, Path(folder)


def crop_box(image: Image.Image, box, bounds) -> tuple[int, int, int, int]:
    sx = image.width / (bounds[2] - bounds[0])
    sy = image.height / (bounds[3] - bounds[1])
    left, top, right, bottom = (
        round((box[0] - bounds[0]) * sx),
        round((box[1] - bounds[1]) * sy),
        round((box[2] - bounds[0]) * sx),
        round((box[3] - bounds[1]) * sy),
    )
    return max(0, left), max(0, top), min(right, image.width), min(bottom, image.height)


def _lines(
    tsv: bytes, pixel_box, page_bounds, image_size
) -> tuple[list[dict], float | None]:
    groups: dict[tuple, list[tuple]] = defaultdict(list)
    offset_x, offset_y = pixel_box[:2]
    sx = (page_bounds[2] - page_bounds[0]) / image_size[0]
    sy = (page_bounds[3] - page_bounds[1]) / image_size[1]
    for row in csv.DictReader(
        io.StringIO(tsv.decode("utf-8-sig")),
        fieldnames=_TSV_FIELDS,
        delimiter="\t",
        quoting=csv.QUOTE_NONE,
    ):
        if row.get("level") != "5" or not (text := (row.get("text") or "").strip()):
            continue
        x, y, width, height = (
            int(row[key]) for key in ("left", "top", "width", "height")
        )
        confidence = float(row["conf"])
        if confidence < 0 or not text:
            continue
        left, top = (
            page_bounds[0] + (x + offset_x) * sx,
            page_bounds[1] + (y + offset_y) * sy,
        )
        key = tuple(row[field] for field in ("block_num", "par_num", "line_num"))
        groups[key].append(
            (text, confidence, left, top, left + width * sx, top + height * sy)
        )
    blocks = []
    scores = []
    for key, line in groups.items():
        text = " ".join(word[0] for word in line)
        scores.extend(word[1] for word in line)
        blocks.append(
            {
                "kind": "paragraph",
                "text": text,
                "bbox": [
                    min(w[2] for w in line),
                    min(w[3] for w in line),
                    max(w[4] for w in line),
                    max(w[5] for w in line),
                ],
                "reading_order": key,
            }
        )
    return blocks, round(sum(scores) / len(scores), 1) if scores else None


def recognize(path: Path, page_number: int, settings: Settings, layout: dict) -> dict:
    selected = _backend(settings)
    missing = "OCR_DISABLED" if not settings.ocr_enabled else "OCR_UNAVAILABLE"
    if not selected:
        return {"blocks": [], "warnings": [missing], "confidence": None}
    backend, command = selected
    deadline = time.monotonic() + settings.ocr_seconds
    blocks = []
    scores = []
    warnings = []
    try:
        with rendered_page(
            path, page_number, settings, settings.ocr_dpi, settings.ocr_seconds
        ) as (image, folder):
            bounds = layout["bounds"]
            expected_ratio = (bounds[2] - bounds[0]) / (bounds[3] - bounds[1])
            if abs(image.width / image.height / expected_ratio - 1) > 0.025:
                return {"blocks": [], "warnings": ["OCR_GEOMETRY"], "confidence": None}
            crops = []
            for index, region in enumerate(layout["ocr_regions"][:MAX_REGIONS]):
                area = crop_box(image, region, bounds)
                if area[2] <= area[0] or area[3] <= area[1]:
                    continue
                crop = folder / f"region-{index}.png"
                ImageOps.autocontrast(image.crop(area).convert("L")).save(crop)
                crops.append((area, str(crop), "3" if region == bounds else "6"))
            for area, result in _recognition_results(
                backend, command, crops, settings, deadline
            ):
                lines, confidence = _lines(result, area, bounds, image.size)
                blocks.extend(lines)
                if confidence is not None:
                    scores.append(confidence)
    except Problem:
        warnings.append("OCR_TIMEOUT")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        warnings.append("OCR_FAILED")
    if not blocks and not warnings:
        warnings.append("OCR_NO_TEXT")
    if scores and min(scores) < settings.ocr_confidence:
        warnings.append("OCR_LOW_CONFIDENCE")
    return {
        "blocks": blocks,
        "warnings": warnings,
        "confidence": round(sum(scores) / len(scores), 1) if scores else None,
    }


def _recognition_results(
    backend: str, command: list[str], crops: list, settings: Settings, deadline: float
):
    if not crops:
        return
    if backend == "wasm":
        arguments = [value for _, file, mode in crops for value in (file, mode)]
        results = json.loads(
            _inspect([*command, *arguments], deadline - time.monotonic())
        )
        for (area, _, _), result in zip(crops, results, strict=True):
            yield area, result.encode("utf-8")
        return
    for area, file, mode in crops:
        yield (
            area,
            _inspect(
                [
                    *command,
                    file,
                    "stdout",
                    *_arguments(settings),
                    "-l",
                    settings.ocr_languages,
                    "--psm",
                    mode,
                    "tsv",
                ],
                deadline - time.monotonic(),
                env=os.environ | {"OMP_THREAD_LIMIT": "1"},
            ),
        )
