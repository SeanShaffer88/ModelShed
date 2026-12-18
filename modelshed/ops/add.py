"""Add: copy a .gguf file into the models directory.

Plain file copy; works without ollama. Refuses non-.gguf files and
refuses to overwrite an existing file unless --force is given. That
is the only overwrite in ModelShed.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from ..core import models_dir
from ..errors import ModelShedError


def run(source: str, force: bool) -> Path:
    src = Path(source)
    if not src.is_file():
        raise ModelShedError(f"file not found: {source}")
    if src.suffix.lower() != ".gguf":
        raise ModelShedError(f"not a .gguf file: {src.name}")
    dest_dir = models_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if dest.exists() and not force:
        raise ModelShedError(
            f"already in the shed: {src.name} (use --force to overwrite)"
        )
    shutil.copy2(src, dest)
    print(f"added {src.name} to {dest_dir}")
    return dest
