import contextlib
import json
import subprocess
import sys
import time
from pathlib import Path

import psutil

from docutranslate.contracts import Problem
from docutranslate.settings import Settings

ERROR_STATUS = {
    "UNSUPPORTED_MEDIA_TYPE": 415,
    "INVALID_PDF": 400,
    "PDF_ENCRYPTED": 422,
    "PROCESSING_LIMIT_EXCEEDED": 422,
    "EXTRACTION_FAILED": 422,
}
MAX_PARSER_RSS = 384 * 1024 * 1024


def _inspect(
    command: list[str], seconds: float, *, env: dict[str, str] | None = None
) -> bytes:
    deadline = time.monotonic() + seconds
    with subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=env,
    ) as parser:
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise Problem(422, "PROCESSING_LIMIT_EXCEEDED")
                try:
                    output, _ = parser.communicate(timeout=min(remaining, 0.05))
                    break
                except subprocess.TimeoutExpired:
                    try:
                        process = psutil.Process(parser.pid)
                        descendants = process.children(recursive=True)
                        if (
                            sum(
                                child.memory_info().rss
                                for child in [process, *descendants]
                            )
                            > MAX_PARSER_RSS
                        ):
                            raise Problem(422, "PROCESSING_LIMIT_EXCEEDED") from None
                    except psutil.NoSuchProcess:
                        continue
            if parser.returncode:
                raise subprocess.CalledProcessError(parser.returncode, command)
            return output
        finally:
            if parser.poll() is None:
                # A Windows virtual-environment launcher can have a Python child.
                try:
                    for child in reversed(
                        psutil.Process(parser.pid).children(recursive=True)
                    ):
                        with contextlib.suppress(psutil.NoSuchProcess):
                            child.kill()
                except psutil.NoSuchProcess:
                    pass
                parser.kill()
                parser.communicate()


def parse_pdf(path: Path, settings: Settings, page_number: int = 0) -> dict:
    try:
        result = _inspect(
            [
                sys.executable,
                "-m",
                "docutranslate.pdf_parser",
                str(path),
                str(settings.max_pages),
                str(page_number),
                str(settings.max_page_chars),
            ],
            settings.parse_seconds,
        )
        response = json.loads(result)
    except (subprocess.CalledProcessError, UnicodeError, ValueError):
        raise Problem(
            422 if page_number else 400,
            "EXTRACTION_FAILED" if page_number else "INVALID_PDF",
        ) from None
    if code := response.get("error"):
        raise Problem(ERROR_STATUS[code], code)
    return response
