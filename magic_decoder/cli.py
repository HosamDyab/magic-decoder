"""Command line."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .search import decode


def clean(text: str) -> str:
    """Decoded text is untrusted, so it must not send commands to the terminal."""
    return "".join(c if c.isprintable() or c in "\n\t" else "\N{REPLACEMENT CHARACTER}" for c in text)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="magic-decoder", description="Unwraps text that was encoded several times.")
    p.add_argument("text", nargs="?", help="the text; leave it out to read from standard input")
    p.add_argument("-f", "--file", type=Path, help="read the data from a file")
    p.add_argument("-d", "--depth", type=int, default=8, help="how many layers at most (default 8)")
    p.add_argument("-a", "--all", action="store_true", help="show other possible readings too")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    data = args.file.read_bytes() if args.file else (args.text or sys.stdin.buffer.read())
    results = decode(data, depth=args.depth)
    if args.json:
        print(
            json.dumps(
                [{"text": r.text, "path": r.path, "score": r.score} for r in results], ensure_ascii=False, indent=2
            )
        )
        return 0 if results else 1
    if not results:
        print("No readable text found.")
        return 1
    for r in results if args.all else results[:1]:
        print(f"{' > '.join(r.path) or 'plain text'}   [score {r.score}]\n\n{clean(r.text)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
