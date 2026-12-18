"""Command line entry point. Parsing only; work lives in modelshed.ops."""

from __future__ import annotations

import argparse
import sys

from .errors import ModelShedError
from .ops import add, info, pull, rm, show
from .ops import list as list_op
from .ops import run as run_op


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="modelshed",
        description="Small, fast local model workbench driving the ollama binary.",
    )
    p.add_argument("--quiet", action="store_true", help="less output")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list installed models and local GGUF files")

    pl = sub.add_parser("pull", help="download a model with ollama")
    pl.add_argument("model")

    r = sub.add_parser("run", help="one-shot prompt to a model (no chat mode)")
    r.add_argument("model")
    r.add_argument("prompt")

    sh = sub.add_parser("show", help="show details for a model")
    sh.add_argument("model")

    rm_p = sub.add_parser("rm", help="remove a model by name, via ollama")
    rm_p.add_argument("model")

    ad = sub.add_parser("add", help="copy a .gguf file into the models directory")
    ad.add_argument("file")
    ad.add_argument("--force", action="store_true",
                    help="overwrite a file with the same name")

    sub.add_parser("info", help="show ollama status and the models directory")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "list":
            return list_op.run()
        elif args.command == "pull":
            pull.run(args.model)
        elif args.command == "run":
            run_op.run_prompt(args.model, args.prompt)
        elif args.command == "show":
            show.run(args.model)
        elif args.command == "rm":
            rm.run(args.model)
        elif args.command == "add":
            add.run(args.file, args.force)
        elif args.command == "info":
            return info.run()
    except ModelShedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
