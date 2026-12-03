import json
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from docutranslate.contracts import ModelStatus
from docutranslate.settings import Settings
from docutranslate.storage import REPO_ROOT
from docutranslate.translation.opus import MODEL_FILES, OpusTranslator

MANIFEST = json.loads(
    (REPO_ROOT / "resources/model-manifest.json").read_text(encoding="utf-8")
)
MAX_INPUT_TOKENS = 256


def model_directory(settings: Settings) -> Path:
    if override := os.getenv("DOCUTRANSLATE_MODEL_DIR"):
        return (REPO_ROOT / override).resolve()
    return settings.paths.root / "models" / MANIFEST["install_directory"]


@lru_cache(maxsize=4)
def _probe(directory: Path, signature: tuple[tuple[int, int, int], ...]) -> ModelStatus:
    if any(size == 0 for size, _, _ in signature):
        return ModelStatus(status="INCOMPATIBLE", reason="Reprepare the local model.")
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; from pathlib import Path; "
                "from docutranslate.translation.opus import OpusTranslator; "
                "OpusTranslator(Path(sys.argv[1]), threads=1)",
                str(directory),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
        if result.returncode == 0:
            return ModelStatus(status="READY")
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ModelStatus(
        status="INCOMPATIBLE", reason="Reprepare the local CPU INT8 model."
    )


def model_status(settings: Settings) -> ModelStatus:
    directory = model_directory(settings)
    try:
        stats = [(directory / name).stat() for name in MODEL_FILES]
    except FileNotFoundError:
        return ModelStatus(status="MISSING", reason="Prepare the local OPUS-MT model.")
    except OSError:
        return ModelStatus(status="INCOMPATIBLE", reason="Check the local model files.")
    signature = tuple(
        (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) for stat in stats
    )
    return _probe(directory, signature)


def load_model(settings: Settings) -> OpusTranslator:
    return OpusTranslator(
        model_directory(settings),
        threads=settings.threads,
        max_input_tokens=MAX_INPUT_TOKENS,
    )
