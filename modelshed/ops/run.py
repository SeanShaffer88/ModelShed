"""Run: one-shot, non-interactive prompt. No chat mode."""

from __future__ import annotations

from ..core import run_ollama


def run_prompt(model: str, prompt: str) -> str:
    proc = run_ollama(["run", model, prompt])
    reply = proc.stdout.strip()
    if reply:
        print(reply)
    return reply
