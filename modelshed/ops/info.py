"""Info: ollama presence and version, models dir, GGUF count.

The models dir and GGUF count are reported even when ollama is
missing; the command then exits non-zero.
"""

from __future__ import annotations

from ..core import find_ollama, get_version, gguf_files, models_dir


def run() -> int:
    path = find_ollama()
    rc = 0
    if path is None:
        print("ollama: not found on PATH")
        rc = 1
    else:
        print(f"ollama: {path}")
        print(f"version: {get_version()}")
    print(f"models dir: {models_dir()}")
    print(f"gguf files: {len(gguf_files())}")
    return rc
