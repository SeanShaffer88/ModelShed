"""Ollama wrapper plus the local GGUF store.

ModelShed drives the real `ollama` binary for model work. It does not
reimplement inference. GGUF files are plain files in one models
directory (env var MODELSHED_DIR, default ~/.modelshed), managed with
plain file copies. All expected failures raise ModelShedError with a
plain message.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .errors import ModelShedError

_SIZE_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")


def find_ollama() -> str | None:
    """Path to the ollama binary, or None when it is not on PATH."""
    return shutil.which("ollama")


def require_ollama() -> str:
    path = find_ollama()
    if path is None:
        raise ModelShedError(
            "ollama not found on PATH. Install Ollama first "
            "(https://ollama.com)."
        )
    return path


def run_ollama(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run ollama with args; a non-zero exit becomes a ModelShedError."""
    exe = require_ollama()
    proc = subprocess.run([exe, *args], capture_output=True, text=True)
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip()
        raise ModelShedError(
            f"ollama failed: {detail}" if detail else "ollama failed"
        )
    return proc


def get_version() -> str:
    """First line of `ollama --version`, e.g. 'ollama version is 0.5.7'."""
    proc = run_ollama(["--version"])
    for line in proc.stdout.splitlines():
        if line.strip():
            return line.strip()
    raise ModelShedError("could not read ollama version")


def list_models() -> list[tuple[str, ...]]:
    """(name, id, size, modified) per installed model.

    Parses the `ollama list` table. The size column is two tokens
    ('4.7 GB') and the modified column is the rest of the line
    ('2 days ago').
    """
    proc = run_ollama(["list"])
    rows = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line or line.upper().startswith("NAME"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        name, model_id = parts[0], parts[1]
        if len(parts) > 3 and parts[3] in _SIZE_UNITS:
            size = f"{parts[2]} {parts[3]}"
            modified = " ".join(parts[4:])
        else:
            size = parts[2]
            modified = " ".join(parts[3:])
        rows.append((name, model_id, size, modified))
    return rows


def models_dir() -> Path:
    """The GGUF store directory: $MODELSHED_DIR or ~/.modelshed."""
    raw = os.environ.get("MODELSHED_DIR")
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".modelshed"


def gguf_files(directory: Path | None = None) -> list[Path]:
    """Sorted .gguf files in the models directory (empty when absent)."""
    d = directory if directory is not None else models_dir()
    if not d.is_dir():
        return []
    return sorted(
        p for p in d.iterdir()
        if p.is_file() and p.suffix.lower() == ".gguf"
    )


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in _SIZE_UNITS:
        if size < 1024 or unit == _SIZE_UNITS[-1]:
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} {_SIZE_UNITS[-1]}"


def print_table(headers: tuple[str, ...], rows: list[tuple[str, ...]]) -> None:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def fmt_row(row: tuple[str, ...]) -> str:
        return "  ".join(
            cell.ljust(widths[i]) for i, cell in enumerate(row)
        ).rstrip()

    print(fmt_row(headers))
    for row in rows:
        print(fmt_row(row))
