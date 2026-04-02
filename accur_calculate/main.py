#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Main CLI entrypoint for accur_calculate.

This file only handles argument parsing and mode dispatch.
Implementation lives in dedicated modules:
- score_mode.py
- eval_mode.py
"""

from __future__ import annotations

import argparse
from typing import Iterable, Optional

try:
    from .eval_mode import register_eval_args, run_eval_mode, validate_eval_args
    from .score_mode import register_score_args, run_score_mode
except ImportError:
    from eval_mode import register_eval_args, run_eval_mode, validate_eval_args
    from score_mode import register_score_args, run_score_mode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run accur_calculate without GUI 1.py."
    )
    parser.add_argument(
        "--mode",
        choices=["score", "eval"],
        default="score",
        help="score: aggregate existing JSON results; eval: run AI evaluation over dataset folders.",
    )

    register_score_args(parser)
    register_eval_args(parser)
    return parser


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mode == "score":
        return run_score_mode(args)

    error = validate_eval_args(args)
    if error:
        print(f"[error] {error}")
        return 2
    return run_eval_mode(args)


if __name__ == "__main__":
    raise SystemExit(main())

