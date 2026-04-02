#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Score aggregation mode for accur_calculate CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List


def register_score_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--file",
        type=str,
        help="[score mode] Path to a single JSON result file.",
    )
    parser.add_argument(
        "--folder",
        type=str,
        help="[score mode] Path to a folder containing JSON result files.",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=3,
        help="[score mode] Correctness threshold on max score per case (default: 3).",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="[score mode] Recursively scan JSON files when --folder is provided.",
    )


def _iter_json_files(folder: Path, recursive: bool) -> List[Path]:
    if recursive:
        files = list(folder.rglob("*.json"))
    else:
        files = list(folder.glob("*.json"))
    return sorted([p for p in files if p.is_file()])


def _extract_scores(case_obj) -> List[int]:
    scores: List[int] = []

    if isinstance(case_obj, list):
        for item in case_obj:
            if isinstance(item, dict) and "score" in item:
                try:
                    scores.append(int(item.get("score", 0)))
                except Exception:
                    continue
        return scores

    if isinstance(case_obj, dict):
        if "score" in case_obj:
            try:
                scores.append(int(case_obj.get("score", 0)))
            except Exception:
                pass
            return scores

        nested = case_obj.get("result")
        if isinstance(nested, list):
            for item in nested:
                if isinstance(item, dict) and "score" in item:
                    try:
                        scores.append(int(item.get("score", 0)))
                    except Exception:
                        continue
    return scores


def summarize_file(file_path: Path, threshold: int) -> Dict[str, float]:
    with file_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError("top-level JSON must be a list")

    total_cases = len(data)
    total_score = 0
    correct_cases = 0
    valid_cases = 0

    for case in data:
        scores = _extract_scores(case)
        if not scores:
            continue
        max_score = max(scores)
        total_score += max_score
        valid_cases += 1
        if max_score >= threshold:
            correct_cases += 1

    avg_score = (total_score / valid_cases) if valid_cases > 0 else 0.0
    accuracy = (correct_cases / valid_cases * 100.0) if valid_cases > 0 else 0.0

    return {
        "total_cases": total_cases,
        "valid_cases": valid_cases,
        "total_score": total_score,
        "correct_cases": correct_cases,
        "avg_score": avg_score,
        "accuracy": accuracy,
    }


def run_single(file_path: Path, threshold: int) -> int:
    if not file_path.exists():
        print(f"[error] file not found: {file_path}")
        return 2

    try:
        result = summarize_file(file_path, threshold=threshold)
    except Exception as exc:
        print(f"[error] failed to process {file_path}: {exc}")
        return 1

    print(file_path)
    print(f"total_cases: {result['total_cases']}")
    print(f"valid_cases: {result['valid_cases']}")
    print(f"avg_score: {result['avg_score']:.2f}")
    print(f"accuracy(score >= {threshold}): {result['accuracy']:.2f}%")
    return 0


def run_folder(folder: Path, threshold: int, recursive: bool) -> int:
    if not folder.exists() or not folder.is_dir():
        print(f"[error] folder not found: {folder}")
        return 2

    files = _iter_json_files(folder, recursive=recursive)
    if not files:
        print(f"[error] no json files found under: {folder}")
        return 2

    total_files = len(files)
    total_valid_cases = 0
    total_correct_cases = 0
    total_score = 0
    ok_files = 0
    failed_files = 0

    for idx, file_path in enumerate(files, 1):
        try:
            result = summarize_file(file_path, threshold=threshold)
            ok_files += 1
            total_valid_cases += int(result["valid_cases"])
            total_correct_cases += int(result["correct_cases"])
            total_score += int(result["total_score"])
            print(
                f"[{idx}/{total_files}] {file_path} | "
                f"avg_score={result['avg_score']:.2f} | "
                f"accuracy={result['accuracy']:.2f}% | "
                f"valid_cases={result['valid_cases']}"
            )
        except Exception as exc:
            failed_files += 1
            print(f"[{idx}/{total_files}] {file_path} | ERROR: {exc}")

    macro_avg_score = (total_score / total_valid_cases) if total_valid_cases > 0 else 0.0
    macro_accuracy = (total_correct_cases / total_valid_cases * 100.0) if total_valid_cases > 0 else 0.0

    print("")
    print("=== Summary ===")
    print(f"files_total: {total_files}")
    print(f"files_ok: {ok_files}")
    print(f"files_failed: {failed_files}")
    print(f"valid_cases_total: {total_valid_cases}")
    print(f"avg_score_overall: {macro_avg_score:.2f}")
    print(f"accuracy_overall(score >= {threshold}): {macro_accuracy:.2f}%")
    return 0 if failed_files == 0 else 1


def run_score_mode(args: argparse.Namespace) -> int:
    if args.threshold < 0:
        print("[error] threshold must be >= 0")
        return 2

    has_file = bool(args.file)
    has_folder = bool(args.folder)
    if has_file == has_folder:
        print("[error] score mode requires exactly one of --file or --folder")
        return 2

    if args.file:
        return run_single(Path(args.file), threshold=args.threshold)
    return run_folder(Path(args.folder), threshold=args.threshold, recursive=args.recursive)

