import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API_ROOT = ROOT / "apps" / "api"


def require_command(name: str) -> str:
    command = shutil.which(name)
    if command is None:
        raise SystemExit(f"Install {name} and make it available on PATH. See docs/DEVELOPMENT.md.")
    return command


def main() -> None:
    pnpm = require_command("pnpm")
    uv = require_command("uv")

    subprocess.run([pnpm, "install", "--frozen-lockfile"], cwd=ROOT, check=True)
    subprocess.run([uv, "sync", "--locked", "--no-python-downloads"], cwd=API_ROOT, check=True)
    subprocess.run(
        [uv, "run", "--locked", "--no-sync", "python", "-m", "alembic", "upgrade", "head"],
        cwd=API_ROOT,
        check=True,
    )


if __name__ == "__main__":
    main()
