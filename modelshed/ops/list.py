"""List: installed ollama models, plus local GGUF files.

The GGUF part works even when ollama is missing; the ollama part then
reports a plain error and the command exits non-zero.
"""

from __future__ import annotations

import sys

from ..core import (
    find_ollama,
    gguf_files,
    human_size,
    list_models,
    models_dir,
    print_table,
)


def run() -> int:
    rc = 0
    printed = False
    if find_ollama() is None:
        print(
            "error: ollama not found on PATH. Install Ollama first "
            "(https://ollama.com).",
            file=sys.stderr,
        )
        rc = 1
    else:
        rows = list_models()
        if rows:
            print_table(("NAME", "ID", "SIZE", "MODIFIED"), rows)
        else:
            print("no models installed")
        printed = True

    files = gguf_files()
    if files:
        if printed:
            print()
        print(f"GGUF files in {models_dir()}:")
        rows = [(p.name, human_size(p.stat().st_size)) for p in files]
        print_table(("FILE", "SIZE"), rows)
    return rc
