# ModelShed

A small, fast, CLI-first local model workbench. It is a purpose-built slice of Ollama: list, pull, run one-shot prompts, show, and remove models, plus a plain folder for your own GGUF files, without a GUI and without ceremony.

ModelShed drives the real `ollama` binary for model work. It does not reimplement inference, and it has no runtime dependencies beyond Python itself.

## Install

```sh
pip install .
```

You also need Ollama on your PATH for the model commands:

- Any platform: install from https://ollama.com

The `add` command, and the GGUF part of `list` and `info`, work without Ollama: they only touch plain files.

## The models directory

GGUF files live in one directory:

- Default: `~/.modelshed`
- Override: set the `MODELSHED_DIR` environment variable.

## Commands

### list — list models and GGUF files

```sh
modelshed list
```

Prints a table of installed models from `ollama list`: name, id, size, modified. When the models directory holds `.gguf` files, a second table follows: file, size.

### pull — download a model

```sh
modelshed pull llama3
modelshed pull mistral:latest
```

### run — one-shot prompt

```sh
modelshed run llama3 "Explain gravity in one sentence."
```

Sends one prompt, prints the reply, exits. There is no interactive chat mode.

### show — model details

```sh
modelshed show llama3
```

### rm — remove a model

```sh
modelshed rm llama3
```

Removal goes through `ollama rm` by name. ModelShed never deletes model data by path.

### add — store a GGUF file

```sh
modelshed add ./my-model.gguf
modelshed add ./my-model.gguf --force
```

Copies the file into the models directory, creating the directory when needed. Non-`.gguf` files are refused, and an existing file with the same name is refused unless `--force` is given.

### info — check the setup

```sh
modelshed info
```

Reports whether ollama was found, its version, the models directory path, and how many GGUF files are stored there.

## Global options

- `--quiet`: less output.

## Scope and safety notes

- One-shot `run` only. No chat UI, no server, no API daemon: ModelShed never starts or manages an Ollama server.
- `rm` removes only ollama models, by name, through ollama itself. No deleting of arbitrary paths.
- The only overwrite anywhere is the explicit `add --force`.
- The only external program it runs is `ollama`.
- Errors are plain messages on stderr with a non-zero exit code. No tracebacks for expected failures, such as a missing ollama or a missing model.

## Known limits

- `run` covers a single prompt and reply. Multi-turn work belongs in the full `ollama` CLI.
- GGUF files in the models directory are stored, not registered with ollama; serving them is ollama's job, not ModelShed's.

## Design rules

- Small: one job, the everyday local-model loop.
- Fast: one ollama call per command, no startup weight.
- Scriptable: tables on stdout, `--quiet`, non-zero exit codes, errors on stderr.

## License

MIT, copyright Sean Shaffer.
