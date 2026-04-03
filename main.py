#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Project main entrypoint for MoA CLI."""

from __future__ import annotations

import argparse
from typing import Optional, Sequence

from dmoa_launcher.cli import run_with_args
from dmoa_launcher.constants import (
    AGGREGATOR_MODELS,
    BACKEND_OPTIONS,
    CHAIN_OPTIONS,
    COMBINE_OPTIONS,
    DEFAULT_BACKEND,
    DEFAULT_BENCHMARK_DIR,
    DEFAULT_PARALLEL,
    DEFAULT_QUESTION_FILE,
    DEFAULT_ROUND,
    DEFAULT_TOKEN,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run MoA tasks from command line.")
    parser.add_argument(
        "--dataset-type",
        choices=["auto", "rare", "challenge", "normal", "question"],
        default="auto",
        help="Input dataset type. Use question to run from --question-file.",
    )
    parser.add_argument(
        "--benchmark-dir",
        default=DEFAULT_BENCHMARK_DIR,
        help="Dataset directory for rare/challenge mode.",
    )
    parser.add_argument(
        "--question-file",
        default=DEFAULT_QUESTION_FILE,
        help="Question file path for question mode.",
    )
    parser.add_argument(
        "--backend",
        choices=BACKEND_OPTIONS,
        default=DEFAULT_BACKEND,
        help="Backend provider name.",
    )
    parser.add_argument(
        "--api-key",
        default="",
        help="Optional API key override for selected backend.",
    )
    parser.add_argument(
        "--api-base-url",
        default="",
        help="Optional API base URL override (required for backend=custom).",
    )
    parser.add_argument(
        "--aggregator-models",
        default=AGGREGATOR_MODELS[0],
        help="Comma-separated aggregator models.",
    )
    parser.add_argument(
        "--tokens",
        default=str(DEFAULT_TOKEN),
        help="Comma-separated token values.",
    )
    parser.add_argument(
        "--tests",
        default="1",
        help="Comma-separated test ids used in output names.",
    )
    parser.add_argument(
        "--chains",
        default="nochain",
        help="Comma-separated chain modes: chain,nochain.",
    )
    parser.add_argument(
        "--rounds",
        default=str(DEFAULT_ROUND),
        help="Comma-separated round ids used in output names.",
    )
    parser.add_argument(
        "--debate-round-num",
        type=int,
        default=2,
        help="Debate rounds for presenter/debater interaction inside MoA.",
    )
    parser.add_argument(
        "--combines",
        default=COMBINE_OPTIONS[0],
        help="Comma-separated combine names.",
    )
    parser.add_argument(
        "--structures",
        default="1",
        help="Comma-separated structure values (1 or 2).",
    )
    parser.add_argument(
        "--agent-counts",
        default="2",
        help="Comma-separated agent counts.",
    )
    parser.add_argument(
        "--parallel",
        type=int,
        default=DEFAULT_PARALLEL,
        help="Parallel worker count.",
    )
    parser.add_argument(
        "--use-reward-model",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Enable or disable reward model scoring.",
    )
    parser.add_argument(
        "--preview-only",
        action="store_true",
        help="Print generated combinations without running tasks.",
    )
    parser.add_argument(
        "--preview-lines",
        type=int,
        default=20,
        help="How many combinations to preview.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run_with_args(args)
    except ValueError as exc:
        print(f"[error] {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
