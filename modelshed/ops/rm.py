"""Rm: remove a model by name, through ollama itself.

ModelShed never deletes model data by path; ollama owns its store.
"""

from __future__ import annotations

from ..core import run_ollama


def run(model: str) -> None:
    run_ollama(["rm", model])
    print(f"removed {model}")
