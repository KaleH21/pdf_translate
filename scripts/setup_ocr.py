"""Explicitly install verified local Tesseract language packs."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "resources/ocr-language-manifest.json").read_text(encoding="utf-8"))
MAX_DOWNLOAD = 16 * 1024 * 1024


def install(lang: str, directory: Path) -> None:
    expected = MANIFEST["languages"][lang]
    target = directory / f"{lang}.traineddata"
    if target.is_file():
        with target.open("rb") as current:
            if hashlib.file_digest(current, "sha256").hexdigest() == expected:
                print(f"{lang}: verified")
                return
        raise SystemExit(f"{target.name} already exists with a different hash. Move it aside first.")
    url = ("https://raw.githubusercontent.com/"
           f"{MANIFEST['project']}/{MANIFEST['revision']}/{target.name}")
    stage = None
    try:
        with NamedTemporaryFile(dir=directory, suffix=".download", delete=False) as output:
            stage = Path(output.name)
            with urlopen(url, timeout=30) as response:
                digest = hashlib.sha256()
                size = 0
                while block := response.read(64 * 1024):
                    size += len(block)
                    if size > MAX_DOWNLOAD:
                        raise SystemExit("OCR language data exceeds the download limit.")
                    digest.update(block)
                    output.write(block)
        if digest.hexdigest() != expected:
            raise SystemExit(f"Unexpected SHA-256 for OCR language {lang}.")
        stage.replace(target)
        print(f"{lang}: installed and verified")
    finally:
        if stage:
            stage.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("languages", nargs="*", metavar="LANG",
                        help="One or more of eng and vie. Defaults to eng.")
    parser.add_argument("--directory", type=Path, default=ROOT / "data/ocr/tessdata")
    args = parser.parse_args()
    languages = args.languages or ["eng"]
    if unknown := set(languages) - MANIFEST["languages"].keys():
        parser.error(f"Unsupported languages: {', '.join(sorted(unknown))}")
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    for lang in languages:
        install(lang, directory)


if __name__ == "__main__":
    main()
