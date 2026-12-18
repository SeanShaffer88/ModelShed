"""Show: print what ollama reports about a model."""

from __future__ import annotations

from ..core import run_ollama


def run(model: str) -> None:
    proc = run_ollama(["show", model])
    out = proc.stdout.strip()
    if out:
        print(out)
