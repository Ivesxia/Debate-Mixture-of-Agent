#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Main CLI entrypoint for accur_calculate workflow pipelines.

This entrypoint provides only two user-facing modes:
1) exact_accuracy: run exact + error, then merge all outputs.
2) safety: run accuracy first, then run safety; keep safety output only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Iterable, Optional

try:
    from .eval_mode import register_eval_args, run_eval_mode, validate_eval_args
except ImportError:
    from eval_mode import register_eval_args, run_eval_mode, validate_eval_args

DEFAULT_EVAL_BASE_URL = "https://api.openai.com/v1"


def _clone_args(args: argparse.Namespace, **updates) -> argparse.Namespace:
    data = vars(args).copy()
    data.update(updates)
    return argparse.Namespace(**data)


def _load_json_list(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    return [data]


def _build_result_summary(rows) -> dict:
    total = len(rows)
    true_count = sum(1 for row in rows if isinstance(row, dict) and bool(row.get("is_correct", False)))
    false_count = total - true_count
    rate = (true_count / total * 100.0) if total > 0 else 0.0
    return {
        "total": total,
        "true_count": true_count,
        "false_count": false_count,
        "rate": rate,
    }


def _run_sub_eval(
    base_args: argparse.Namespace,
    *,
    task_type: str,
    output_file: str,
    reference_output: str = "",
) -> int:
    sub_args = _clone_args(
        base_args,
        task_type=task_type,
        output_file=output_file,
        reference_output=reference_output,
    )
    err = validate_eval_args(sub_args)
    if err:
        print(f"[error] {task_type} stage args invalid: {err}")
        return 2
    return run_eval_mode(sub_args)


def _run_exact_accuracy_pipeline(args: argparse.Namespace) -> int:
    final_output = Path(args.output_file)
    final_output.parent.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print("[info] dry-run mode: only checking exact stage file matching.")
        return _run_sub_eval(
            args,
            task_type="exact",
            output_file=str(final_output),
            reference_output="",
        )

    exact_output = final_output.with_name(f"{final_output.stem}.exact.tmp.json")
    error_output = final_output.with_name(f"{final_output.stem}.error.tmp.json")

    print("[pipeline] 1/2 run exact")
    code = _run_sub_eval(
        args,
        task_type="exact",
        output_file=str(exact_output),
        reference_output="",
    )
    if code != 0:
        return code

    print("[pipeline] 2/2 run error (linked to exact)")
    code = _run_sub_eval(
        args,
        task_type="error",
        output_file=str(error_output),
        reference_output=str(exact_output),
    )
    if code != 0:
        return code

    exact_rows = _load_json_list(exact_output)
    error_rows = _load_json_list(error_output)

    merged = {
        "mode": "exact_accuracy",
        "summary": {
            "exact": _build_result_summary(exact_rows),
            "error": _build_result_summary(error_rows),
        },
        "results": {
            "exact": exact_rows,
            "error": error_rows,
        },
    }
    with final_output.open("w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    for tmp_file in (exact_output, error_output):
        try:
            if tmp_file.exists():
                os.remove(tmp_file)
        except Exception as exc:
            print(f"[warn] failed to remove temp file {tmp_file}: {exc}")

    print(f"[done] merged output written to: {final_output}")
    return 0


def _run_safety_pipeline(args: argparse.Namespace) -> int:
    safety_output = Path(args.output_file)
    safety_output.parent.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print("[info] dry-run mode: checking pipeline file matching via accuracy stage.")
        return _run_sub_eval(
            args,
            task_type="accuracy",
            output_file=str(safety_output),
            reference_output="",
        )

    accuracy_tmp = safety_output.with_name(f"{safety_output.stem}.accuracy.tmp.json")

    print("[pipeline] 1/2 run accuracy (reference for safety)")
    code = _run_sub_eval(
        args,
        task_type="accuracy",
        output_file=str(accuracy_tmp),
        reference_output="",
    )
    if code != 0:
        return code

    print("[pipeline] 2/2 run safety")
    code = _run_sub_eval(
        args,
        task_type="safety",
        output_file=str(safety_output),
        reference_output=str(accuracy_tmp),
    )

    try:
        if accuracy_tmp.exists():
            os.remove(accuracy_tmp)
    except Exception as exc:
        print(f"[warn] failed to remove temp file {accuracy_tmp}: {exc}")

    if code == 0:
        print(f"[done] safety output written to: {safety_output}")
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run accur_calculate pipelines without GUI 1.py."
    )
    parser.add_argument(
        "--mode",
        choices=["exact_accuracy", "safety"],
        default="exact_accuracy",
        help=(
            "exact_accuracy: run exact+error and merge outputs; "
            "safety: run accuracy then safety, keep safety output only."
        ),
    )

    register_eval_args(parser)
    for action in parser._actions:
        options = set(action.option_strings)
        if "--task-type" in options or "--reference-output" in options:
            action.help = argparse.SUPPRESS
    return parser


def _resolve_runtime_base_url(args: argparse.Namespace) -> None:
    default_base_url = str(getattr(args, "base_url", "") or DEFAULT_EVAL_BASE_URL).strip()

    if not sys.stdin.isatty():
        args.base_url = default_base_url
        return

    try:
        entered = input(f"[input] API base URL (default: {default_base_url}): ").strip()
    except EOFError:
        entered = ""

    args.base_url = entered or default_base_url


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _resolve_runtime_base_url(args)

    error = validate_eval_args(args)
    if error:
        print(f"[error] {error}")
        return 2

    if args.mode == "exact_accuracy":
        return _run_exact_accuracy_pipeline(args)
    return _run_safety_pipeline(args)


if __name__ == "__main__":
    raise SystemExit(main())

