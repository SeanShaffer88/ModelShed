"""ModelShed tests: a fake ollama shell script on PATH.

No real ollama is needed. The fake mimics the real CLI for the
subcommands ModelShed uses (list, pull, run, show, rm, --version)
with canned output and simple state: one file per model in
$MODELSHED_FAKE_STATE/models, holding id/size/modified fields.
MODELSHED_DIR points at a temp dir for the GGUF store.
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

from modelshed import cli

FAKE_OLLAMA = r"""#!/bin/sh
state="${MODELSHED_FAKE_STATE:?MODELSHED_FAKE_STATE is not set}"
models="$state/models"
mkdir -p "$models"

cmd="$1"
if [ $# -gt 0 ]; then shift; fi

field() {
  sed -n "s/^$2=//p" "$1"
}

model_file() {
  f="$models/$1"
  if [ -f "$f" ]; then echo "$f"; return 0; fi
  return 1
}

case "$cmd" in
  --version)
    echo "ollama version is 0.5.7"
    ;;
  list)
    echo "NAME    ID    SIZE    MODIFIED"
    for f in "$models"/*; do
      [ -f "$f" ] || continue
      echo "$(basename "$f")    $(field "$f" id)    $(field "$f" size)    $(field "$f" modified)"
    done
    ;;
  pull)
    f="$models/$1"
    if [ ! -f "$f" ]; then
      {
        echo "id=pulled123456"
        echo "size=1.0 GB"
        echo "modified=just now"
      } > "$f"
    fi
    echo "success"
    ;;
  run)
    model="$1"
    if ! model_file "$model" >/dev/null; then
      echo "Error: model '$model' not found" >&2
      exit 1
    fi
    echo "Fake reply from $model."
    ;;
  show)
    if ! f=$(model_file "$1"); then
      echo "Error: model '$1' not found" >&2
      exit 1
    fi
    echo "Model: $1"
    echo "Size: $(field "$f" size)"
    ;;
  rm)
    if ! f=$(model_file "$1"); then
      echo "Error: model '$1' not found" >&2
      exit 1
    fi
    rm "$f"
    echo "deleted '$1'"
    ;;
  *)
    echo "ollama: '$cmd' is not an ollama command" >&2
    exit 1
    ;;
esac
exit 0
"""


@pytest.fixture()
def fake_ollama(tmp_path, monkeypatch):
    """Put the fake ollama on PATH with one seeded model.

    Returns (state_dir, shed_dir). The seeded model is llama3:latest.
    MODELSHED_DIR points at an empty shed dir.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "ollama"
    script.write_text(FAKE_OLLAMA)
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    state = tmp_path / "state"
    models = state / "models"
    models.mkdir(parents=True)
    (models / "llama3:latest").write_text(
        "id=abc123def456\nsize=4.7 GB\nmodified=2 days ago\n"
    )
    shed = tmp_path / "shed"
    shed.mkdir()
    monkeypatch.setenv(
        "PATH", str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
    )
    monkeypatch.setenv("MODELSHED_FAKE_STATE", str(state))
    monkeypatch.setenv("MODELSHED_DIR", str(shed))
    return state, shed


@pytest.fixture()
def no_ollama(tmp_path, monkeypatch):
    """PATH with nothing on it, plus a shed dir with one GGUF file."""
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    shed = tmp_path / "shed"
    shed.mkdir()
    (shed / "tiny.gguf").write_bytes(b"GGUF" + b"\0" * 100)
    monkeypatch.setenv("PATH", str(empty))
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

def test_python_m_modelshed(fake_ollama):
    env = dict(os.environ)
    proc = subprocess.run(
        ["python3", "-m", "modelshed", "info"],
        capture_output=True, text=True, env=env,
        cwd=str(Path(__file__).resolve().parent.parent),
    )
    assert proc.returncode == 0, proc.stderr
    assert "ollama version is 0.5.7" in proc.stdout
