"""ModelShed tests with an isolated, platform-neutral Ollama double."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from modelshed import cli, core
from modelshed.ops import info as info_op, list as list_op


def fake_lookup(monkeypatch, result):
    for module in (core, info_op, list_op):
        monkeypatch.setattr(module, "find_ollama", lambda: result)

@pytest.fixture()
def fake_ollama(tmp_path, monkeypatch):
    """Emulate the Ollama process boundary without touching the live runtime."""
    binary = str(tmp_path / "fixture-ollama")
    models = {"llama3:latest": ("abc123def456", "4.7 GB", "2 days ago")}
    shed = tmp_path / "shed"
    shed.mkdir()

    def fake_run(command, *, capture_output, text):
        assert command[0] == binary and capture_output and text
        op, *args = command[1:]
        def result(out="", err="", code=0):
            return subprocess.CompletedProcess(command, code, out, err)
        if op == "--version":
            return result("ollama version is 0.5.7\n")
        if op == "list":
            rows = ["NAME    ID    SIZE    MODIFIED"]
            rows.extend("    ".join((name, *fields)) for name, fields in models.items())
            return result("\n".join(rows) + "\n")
        model, *rest = args
        if op == "pull":
            models.setdefault(model, ("pulled123456", "1.0 GB", "just now"))
            return result("success\n")
        if model not in models:
            return result(err=f"Error: model '{model}' not found\n", code=1)
        if op == "run":
            assert len(rest) == 1
            return result(f"Fake reply from {model}.\n")
        if op == "show":
            return result(f"Model: {model}\nSize: {models[model][1]}\n")
        if op == "rm":
            del models[model]
            return result(f"deleted '{model}'\n")
        raise AssertionError(f"unexpected Ollama operation: {op}")

    fake_lookup(monkeypatch, binary)
    monkeypatch.setattr(core.subprocess, "run", fake_run)
    monkeypatch.setenv("MODELSHED_DIR", str(shed))
    return models, shed


@pytest.fixture()
def no_ollama(tmp_path, monkeypatch):
    """No system Ollama or external PATH lookup can leak into these tests."""
    shed = tmp_path / "shed"
    shed.mkdir()
    (shed / "tiny.gguf").write_bytes(b"GGUF-fixture")
    fake_lookup(monkeypatch, None)
    monkeypatch.setenv("MODELSHED_DIR", str(shed))
    return shed


# ---------- list ----------

def test_list_models_and_gguf(fake_ollama, capsys):
    _, shed = fake_ollama
    (shed / "tiny.gguf").write_bytes(b"GGUF" + b"\0" * 2044)
    assert cli.main(["list"]) == 0
    out = capsys.readouterr().out
    assert "llama3:latest" in out and "abc123def456" in out
    assert "4.7 GB" in out and "2 days ago" in out
    assert "tiny.gguf" in out and "2.0 KB" in out


def test_list_no_gguf_no_second_table(fake_ollama, capsys):
    assert cli.main(["list"]) == 0
    out = capsys.readouterr().out
    assert "llama3:latest" in out
    assert "GGUF files" not in out


def test_list_gguf_works_without_ollama(no_ollama, capsys):
    assert cli.main(["list"]) == 1
    captured = capsys.readouterr()
    assert "tiny.gguf" in captured.out
    assert "ollama not found" in captured.err
    assert "Traceback" not in captured.err


# ---------- pull ----------

def test_pull(fake_ollama, capsys):
    assert cli.main(["pull", "mistral:latest"]) == 0
    assert "pulled mistral:latest" in capsys.readouterr().out
    assert cli.main(["list"]) == 0
    assert "mistral:latest" in capsys.readouterr().out


# ---------- run ----------

def test_run_one_shot(fake_ollama, capsys):
    assert cli.main(["run", "llama3:latest", "say hi"]) == 0
    assert "Fake reply from llama3:latest." in capsys.readouterr().out


def test_run_missing_model(fake_ollama, capsys):
    assert cli.main(["run", "ghost:latest", "hi"]) == 1
    assert "not found" in capsys.readouterr().err


# ---------- show ----------

def test_show(fake_ollama, capsys):
    assert cli.main(["show", "llama3:latest"]) == 0
    out = capsys.readouterr().out
    assert "Model: llama3:latest" in out and "4.7 GB" in out


def test_show_missing_model(fake_ollama, capsys):
    assert cli.main(["show", "ghost:latest"]) == 1
    assert "not found" in capsys.readouterr().err


# ---------- rm ----------

def test_rm(fake_ollama, capsys):
    assert cli.main(["rm", "llama3:latest"]) == 0
    assert "removed llama3:latest" in capsys.readouterr().out
    assert cli.main(["list"]) == 0
    assert "llama3:latest" not in capsys.readouterr().out


def test_rm_missing_model(fake_ollama, capsys):
    assert cli.main(["rm", "ghost:latest"]) == 1
    assert "not found" in capsys.readouterr().err


# ---------- add ----------

def test_add_copies_gguf(fake_ollama, tmp_path, capsys):
    _, shed = fake_ollama
    src = tmp_path / "new.gguf"
    src.write_bytes(b"GGUF-data")
    assert cli.main(["add", str(src)]) == 0
    assert "added new.gguf" in capsys.readouterr().out
    assert (shed / "new.gguf").read_bytes() == b"GGUF-data"


def test_add_creates_shed_dir(fake_ollama, tmp_path, monkeypatch, capsys):
    shed = tmp_path / "fresh-shed"
    monkeypatch.setenv("MODELSHED_DIR", str(shed))
    src = tmp_path / "new.gguf"
    src.write_bytes(b"GGUF-data")
    assert cli.main(["add", str(src)]) == 0
    assert (shed / "new.gguf").is_file()


def test_add_refuses_non_gguf(fake_ollama, tmp_path, capsys):
    _, shed = fake_ollama
    src = tmp_path / "notes.txt"
    src.write_text("hello")
    assert cli.main(["add", str(src)]) == 1
    assert "not a .gguf file" in capsys.readouterr().err
    assert not (shed / "notes.txt").exists()


def test_add_refuses_overwrite_then_force(fake_ollama, tmp_path, capsys):
    _, shed = fake_ollama
    src = tmp_path / "dup.gguf"
    src.write_bytes(b"first")
    assert cli.main(["add", str(src)]) == 0
    capsys.readouterr()
    src.write_bytes(b"second")
    assert cli.main(["add", str(src)]) == 1
    err = capsys.readouterr().err
    assert "already in the shed" in err and "--force" in err
    assert (shed / "dup.gguf").read_bytes() == b"first"
    assert cli.main(["add", str(src), "--force"]) == 0
    assert (shed / "dup.gguf").read_bytes() == b"second"


def test_add_missing_file(fake_ollama, tmp_path, capsys):
    assert cli.main(["add", str(tmp_path / "ghost.gguf")]) == 1
    assert "file not found" in capsys.readouterr().err


def test_add_works_without_ollama(no_ollama, tmp_path, capsys):
    src = tmp_path / "extra.gguf"
    src.write_bytes(b"GGUF-more")
    assert cli.main(["add", str(src)]) == 0
    assert (no_ollama / "extra.gguf").read_bytes() == b"GGUF-more"


# ---------- info ----------

def test_info(fake_ollama, capsys):
    _, shed = fake_ollama
    (shed / "a.gguf").write_bytes(b"x")
    (shed / "b.gguf").write_bytes(b"y")
    assert cli.main(["info"]) == 0
    out = capsys.readouterr().out
    assert "ollama version is 0.5.7" in out
    assert f"models dir: {shed}" in out
    assert "gguf files: 2" in out


def test_info_without_ollama(no_ollama, capsys):
    assert cli.main(["info"]) == 1
    out = capsys.readouterr().out
    assert "ollama: not found on PATH" in out
    assert "gguf files: 1" in out


# ---------- missing binary ----------

def test_missing_binary_pull(no_ollama, capsys):
    assert cli.main(["pull", "llama3:latest"]) == 1
    err = capsys.readouterr().err
    assert "ollama not found" in err
    assert "Traceback" not in err


def test_missing_binary_run(no_ollama, capsys):
    assert cli.main(["run", "llama3:latest", "hi"]) == 1
    assert "ollama not found" in capsys.readouterr().err


# ---------- module entry point ----------

def test_python_m_modelshed():
    proc = subprocess.run(
        [sys.executable, "-m", "modelshed", "--help"],
        capture_output=True, text=True,
        cwd=Path(__file__).resolve().parent.parent,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr
    assert "modelshed" in proc.stdout
