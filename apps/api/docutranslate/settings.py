import os
from dataclasses import dataclass, field

from docutranslate.storage import StoragePaths


def limit(name: str, default: int, maximum: int) -> int:
    value = int(os.getenv(f"DOCUTRANSLATE_{name}", str(default)))
    if not 1 <= value <= maximum:
        raise ValueError(f"DOCUTRANSLATE_{name} must be between 1 and {maximum}")
    return value


@dataclass(frozen=True)
class Settings:
    paths: StoragePaths = field(default_factory=StoragePaths.from_environment)
    upload_bytes: int = 32 * 1024 * 1024
    max_pages: int = 300
    parse_seconds: int = 15
    max_page_chars: int = 40_000
    batch_size: int = 8
    threads: int = 2
    origins: tuple[str, ...] = ("http://127.0.0.1:3000", "http://localhost:3000")

    @classmethod
    def from_environment(cls) -> "Settings":
        origins = os.getenv("DOCUTRANSLATE_WEB_ORIGINS")
        return cls(
            upload_bytes=limit("UPLOAD_MIB", 32, 128) * 1024 * 1024,
            max_pages=limit("MAX_PAGES", 300, 1000),
            parse_seconds=limit("PARSE_SECONDS", 15, 60),
            max_page_chars=limit("MAX_PAGE_CHARS", 40_000, 100_000),
            batch_size=limit("BATCH_SIZE", 8, 16),
            threads=limit("CPU_THREADS", 2, 8),
            **(
                {"origins": tuple(item.strip() for item in origins.split(","))}
                if origins
                else {}
            ),
        )
