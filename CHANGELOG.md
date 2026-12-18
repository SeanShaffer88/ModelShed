# Changelog

## [Unreleased]

## [1.0.0] - 2026-12-18

### Added
- `list` command: list installed models from `ollama list` in a table (name, id, size, modified), plus a second table of `.gguf` files in the models directory (file, size) when any exist.
- `pull` command: download a model with `ollama pull`.
- `run` command: one-shot, non-interactive prompt to a model; prints the reply. No chat mode.
- `show` command: print `ollama show` details for a model.
- `rm` command: remove a model by name, through `ollama rm`.
- `add` command: copy a `.gguf` file into the models directory (`MODELSHED_DIR`, default `~/.modelshed`); refuses non-.gguf files and refuses to overwrite unless `--force` is given.
- `info` command: report whether ollama is found, its version, the models directory path, and the GGUF file count.
- `add`, and the GGUF parts of `list` and `info`, work without ollama installed.
- Safety by design: no deleting of arbitrary paths, and no overwrites except the explicit `add --force`.
- Global `--quiet`.
- Plain error on stderr with a non-zero exit code when ollama is missing; no tracebacks for expected errors.
- Python standard library only at runtime; ollama is driven as an external binary via subprocess.

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
-

### Security
-
