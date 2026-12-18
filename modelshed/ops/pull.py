"""Pull: download a model with ollama."""

from __future__ import annotations

from ..core import run_ollama


def run(model: str) -> None:
    run_ollama(["pull", model])
    print(f"pulled {model}")
