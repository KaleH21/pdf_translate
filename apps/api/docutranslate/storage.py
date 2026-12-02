import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True, slots=True)
class StoragePaths:
    root: Path

    @classmethod
    def from_environment(cls) -> "StoragePaths":
        root = Path(os.environ.get("DOCUTRANSLATE_DATA_DIR") or "data").expanduser()
        return cls((REPO_ROOT / root).resolve())

    @property
    def database(self) -> Path:
        return self.root / "docutranslate.sqlite3"

    @property
    def sources(self) -> Path:
        return self.root / "sources"

    @property
    def exports(self) -> Path:
        return self.root / "exports"

    @property
    def temporary(self) -> Path:
        return self.root / "tmp"

    def initialize(self) -> None:
        for directory in (self.sources, self.exports, self.temporary):
            directory.mkdir(parents=True, exist_ok=True)
