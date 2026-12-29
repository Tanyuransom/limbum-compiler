"""Entrypoint for `python -m limbum_compiler`."""

from __future__ import annotations

import sys

from limbum_compiler.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
