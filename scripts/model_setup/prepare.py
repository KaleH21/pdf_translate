import argparse
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "resources" / "model-manifest.json"


def verify(path: Path, expected_hash: str) -> None:
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != expected_hash:
        raise ValueError(
            f"SHA-256 mismatch for {path.name}. Move it aside and run setup again."
        )


def prepare(output: Path) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if output.exists():
        raise FileExistsError(f"Model output already exists: {output}")

    revision = manifest["revision"]
    source_dir = (
        output.parent / "sources" / f"{manifest['install_directory']}-{revision[:7]}"
    )
    source_dir.mkdir(parents=True, exist_ok=True)
    base_url = f"https://huggingface.co/{manifest['id']}/resolve/{revision}"
    for name, digest in manifest["source_sha256"].items():
        path = source_dir / name
        if path.is_file():
            verify(path, digest)
            continue
        print(f"Downloading {name}", flush=True)
        with tempfile.TemporaryDirectory(dir=source_dir) as directory:
            download = Path(directory) / name
            with (
                urlopen(f"{base_url}/{name}", timeout=60) as response,
                download.open("wb") as file,
            ):
                shutil.copyfileobj(response, file)
            verify(download, digest)
            download.replace(path)

    # All converter inputs are local after verification.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from ctranslate2.converters import TransformersConverter

    print("Converting verified Marian weights to CTranslate2 INT8", flush=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        converted = Path(directory) / "converted"
        converter = TransformersConverter(
            str(source_dir),
            copy_files=["source.spm", "target.spm"],
        )
        converter.convert(str(converted), quantization="int8")
        for name in manifest["runtime"]["required_files"]:
            if not (converted / name).is_file():
                raise RuntimeError(f"Conversion did not produce {name}")
        converted.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Prepare the pinned local OPUS-MT checkpoint."
    )
    storage = (
        ROOT / Path(os.environ.get("DOCUTRANSLATE_DATA_DIR") or "data").expanduser()
    ).resolve()
    parser.add_argument(
        "--output", type=Path, default=storage / "models" / "opus-mt-en-vi"
    )
    try:
        prepare(parser.parse_args().output.resolve())
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Model setup failed: {error}\n")
