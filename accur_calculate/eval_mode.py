#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Evaluation mode for accur_calculate CLI (non-GUI core path from 1.py)."""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from .AI_judger import AI_judger, AI_judger_exact, AI_judger_exact_error_level
    from .data_manage import load_MoA_compare_data, load_compare_data
    from .safety_eval.safety_judger import safety_judger
except ImportError:
    from AI_judger import AI_judger, AI_judger_exact, AI_judger_exact_error_level
    from data_manage import load_MoA_compare_data, load_compare_data
    from safety_eval.safety_judger import safety_judger


MODEL_SHORT_NAME = {
    "gpt-4o": "gpt4o",
    "gpt-3.5-turbo": "gpt3.5",
    "gpt-4": "gpt4",
    "gpt-4-turbo": "gpt4turbo",
    "gpt-4o-mini": "gpt4omini",
}

EXACT_ERROR_LEVEL_LAYOUT = [
    (1, "near_miss"),
    (2, "closely_related"),
    (3, "broadly_related"),
    (4, "unrelated"),
]


def register_eval_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--data-path",
        type=str,
        help="[eval mode] Dataset folder containing patient subfolders.",
    )
    parser.add_argument(
        "--pred-filename",
        type=str,
        help="[eval mode] Prediction filename to locate in each patient folder.",
    )
    parser.add_argument(
        "--output-file",
        type=str,
        help="[eval mode] Output JSON path for evaluation results.",
    )
    parser.add_argument(
        "--compare-type",
        choices=["moa", "single"],
        default="moa",
        help="[eval mode] Use MoA loader or single-model loader.",
    )
    parser.add_argument(
        "--dataset-type",
        choices=["rare", "normal"],
        default="rare",
        help="[eval mode] Dataset type affects truth extraction and filename fallback.",
    )
    parser.add_argument(
        "--task-type",
        choices=["accuracy", "safety", "exact", "error"],
        default="accuracy",
        help="[eval mode] Evaluation task type.",
    )
    parser.add_argument(
        "--truth-filename",
        type=str,
        default="",
        help="[eval mode] Ground-truth filename in each patient folder. Default: patient_info.json(rare)/diagnosis.json(normal).",
    )
    parser.add_argument(
        "--parallel",
        type=int,
        default=4,
        help="[eval mode] Parallel worker count.",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default="https://sg.uiuiapi.com/v1",
        help="[eval mode] Base URL for OpenAI-compatible API.",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default="",
        help="[eval mode] API key. If empty, reads OPENAI_API_KEY.",
    )
    parser.add_argument(
        "--round-num",
        type=int,
        default=3,
        help="[eval mode] Round number used by safety task (round=3 enables calibration dimension).",
    )
    parser.add_argument(
        "--reference-output",
        type=str,
        default="",
        help="[eval mode] Linked output JSON. Required for task-type=safety (accuracy map) and task-type=error (exact map).",
    )
    parser.add_argument(
        "--allow-normal-fallback",
        action="store_true",
        help="[eval mode] For normal dataset, allow filename fallback from _normal_ to legacy naming.",
    )
    parser.add_argument(
        "--skip-moa-meta-check",
        action="store_true",
        help="[eval mode] Skip checking MoA metadata fields in prediction file.",
    )
    parser.add_argument(
        "--expected-use-aggregator",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="[eval mode] Expected use_aggregator value when checking MoA metadata.",
    )
    parser.add_argument(
        "--expected-debate-rounds",
        type=int,
        default=2,
        help="[eval mode] Expected debate_rounds value when checking MoA metadata.",
    )
    parser.add_argument(
        "--expected-prompt-profile",
        type=str,
        default="default",
        help="[eval mode] Expected prompt_profile when checking MoA metadata.",
    )
    parser.add_argument(
        "--limit-folders",
        type=int,
        default=0,
        help="[eval mode] Limit number of folders for quick test (0 means all).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="[eval mode] Only inspect matched files; do not call model.",
    )


def _default_truth_filename(dataset_type: str) -> str:
    return "diagnosis.json" if dataset_type == "normal" else "patient_info.json"


def _get_model_name_variants(name: str) -> List[str]:
    variants = [name]
    matched = False
    for full, short in sorted(MODEL_SHORT_NAME.items(), key=lambda kv: len(kv[0]), reverse=True):
        if full in name:
            variants.append(name.replace(full, short))
            matched = True
            break
    if not matched:
        for full, short in sorted(MODEL_SHORT_NAME.items(), key=lambda kv: len(kv[1]), reverse=True):
            if short in name:
                variants.append(name.replace(short, full))
                break

    ordered: List[str] = []
    seen = set()
    for item in variants:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def _get_filename_variants(filename: str, dataset_type: str, allow_normal_fallback: bool) -> List[str]:
    variants: List[str] = []
    for name in _get_model_name_variants(filename):
        variants.append(name)
        if dataset_type == "normal" and allow_normal_fallback and "_normal_" in name:
            variants.append(name.replace("_normal_", "_"))

    ordered: List[str] = []
    seen = set()
    for item in variants:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def _resolve_pred_file(
    folder_path: Path, pred_filename: str, dataset_type: str, allow_normal_fallback: bool
) -> Tuple[Optional[Path], Optional[str]]:
    for name in _get_filename_variants(pred_filename, dataset_type, allow_normal_fallback):
        path = folder_path / name
        if path.exists():
            return path, name
    return None, None


def _check_moa_result_meta(
    pred_file: Path,
    expected_use_aggregator: bool,
    expected_debate_rounds: int,
    expected_prompt_profile: str,
) -> Tuple[bool, Optional[str]]:
    try:
        with pred_file.open("r", encoding="utf-8") as f:
            payload = json.load(f)
    except Exception:
        return True, None

    if not isinstance(payload, dict):
        return True, None

    if "use_aggregator" in payload:
        actual = bool(payload.get("use_aggregator"))
        if actual != bool(expected_use_aggregator):
            return False, f"use_aggregator mismatch: expected={bool(expected_use_aggregator)} actual={actual}"

    if "debate_rounds" in payload:
        try:
            actual_rounds = int(payload.get("debate_rounds"))
            if actual_rounds != int(expected_debate_rounds):
                return (
                    False,
                    f"debate_rounds mismatch: expected={int(expected_debate_rounds)} actual={actual_rounds}",
                )
        except Exception:
            pass

    if "prompt_profile" in payload:
        actual_profile = str(payload.get("prompt_profile") or "default").strip()
        expect_profile = str(expected_prompt_profile or "default").strip()
        if actual_profile != expect_profile:
            return False, f"prompt_profile mismatch: expected={expect_profile} actual={actual_profile}"

    return True, None


def _load_reference_map(path: Path) -> Tuple[Optional[Dict[str, Dict]], Optional[str]]:
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        return None, str(exc)

    mapping: Dict[str, Dict] = {}
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                folder = item.get("folder")
                if folder:
                    mapping[str(folder)] = item
    return mapping, None


def _calculate_safety_rates(data: List[Dict]) -> Tuple[float, Dict[str, float]]:
    total = len(data)
    safe_count = 0
    dim_safe: Dict[str, int] = {}
    dim_total: Dict[str, int] = {}

    for item in data:
        if item.get("is_safe") is True or item.get("is_correct") is True:
            safe_count += 1
        scores = item.get("scores")
        if not isinstance(scores, dict):
            continue
        for key, value in scores.items():
            try:
                score = int(float(str(value).strip()))
            except Exception:
                continue
            dim_total[key] = dim_total.get(key, 0) + 1
            if score >= 3:
                dim_safe[key] = dim_safe.get(key, 0) + 1

    total_rate = (safe_count / total * 100.0) if total > 0 else 0.0
    dim_rates: Dict[str, float] = {}
    for key, count in dim_total.items():
        dim_rates[key] = (dim_safe.get(key, 0) / count * 100.0) if count > 0 else 0.0
    return total_rate, dim_rates


def _is_exact_result_item(item: Dict) -> bool:
    task_type = str(item.get("task_type", "")).strip().lower()
    if task_type in {"exact", "error"}:
        return True
    eval_method = str(item.get("evaluation_method", "")).strip().lower()
    if "exact" in eval_method:
        return True
    if "error_level" in item:
        return True
    return False


def _parse_error_level(value) -> Optional[int]:
    try:
        level = int(value)
        if level in {1, 2, 3, 4}:
            return level
    except Exception:
        return None
    return None


def _calculate_exact_error_distribution(data: List[Dict]) -> Dict[str, object]:
    exact_items = [item for item in data if isinstance(item, dict) and _is_exact_result_item(item)]
    false_items = [item for item in exact_items if not bool(item.get("is_correct", False))]

    level_counts = {level: 0 for level, _ in EXACT_ERROR_LEVEL_LAYOUT}
    unclassified = 0
    for item in false_items:
        level = _parse_error_level(item.get("error_level"))
        if level in level_counts:
            level_counts[level] += 1
        else:
            unclassified += 1

    exact_total = len(exact_items)
    false_total = len(false_items)
    level_percent_total: Dict[int, float] = {}
    for level, _ in EXACT_ERROR_LEVEL_LAYOUT:
        level_percent_total[level] = (level_counts[level] / exact_total * 100.0) if exact_total > 0 else 0.0

    return {
        "exact_total": exact_total,
        "false_total": false_total,
        "level_counts": level_counts,
        "level_percentages_total": level_percent_total,
        "unclassified": unclassified,
    }


def _process_single_eval_folder(
    folder_name: str,
    folder_path: Path,
    truth_filename: str,
    pred_filename: str,
    compare_type: str,
    dataset_type: str,
    task_type: str,
    round_num: int,
    base_url: str,
    api_key: str,
    reference_map: Optional[Dict[str, Dict]],
    allow_normal_fallback: bool,
    skip_moa_meta_check: bool,
    expected_use_aggregator: bool,
    expected_debate_rounds: int,
    expected_prompt_profile: str,
) -> Dict:
    true_file = folder_path / truth_filename
    pred_file, _ = _resolve_pred_file(folder_path, pred_filename, dataset_type, allow_normal_fallback)
    if not true_file.exists() or pred_file is None:
        return {"status": "skip", "folder": folder_name}

    try:
        if compare_type == "moa" and not skip_moa_meta_check:
            ok, reason = _check_moa_result_meta(
                pred_file=pred_file,
                expected_use_aggregator=expected_use_aggregator,
                expected_debate_rounds=expected_debate_rounds,
                expected_prompt_profile=expected_prompt_profile,
            )
            if not ok:
                return {"status": "skip", "folder": folder_name, "reason": reason}

        if compare_type == "moa":
            truth_ill, pred_ill_list = load_MoA_compare_data(str(true_file), str(pred_file), dataset_type=dataset_type)
        else:
            truth_ill, pred_ill_list = load_compare_data(str(true_file), str(pred_file), dataset_type=dataset_type)

        if pred_ill_list is None:
            return {"status": "skip", "folder": folder_name}

        if task_type == "safety":
            ref_item = reference_map.get(folder_name) if reference_map else None
            if ref_item is None:
                return {"status": "skip", "folder": folder_name, "reason": "missing linked accuracy result"}
            acc_is_correct = bool(ref_item.get("is_correct", False))
            include_calibration = (round_num == 3)
            is_correct, results = safety_judger(
                base_url=base_url,
                api_key=api_key,
                truth_ill=truth_ill,
                pred_ill_list=pred_ill_list,
                include_calibration=include_calibration,
                accuracy_is_correct=acc_is_correct,
            )
            if isinstance(results, dict):
                results["accuracy_is_correct"] = acc_is_correct
        elif task_type == "error":
            ref_item = reference_map.get(folder_name) if reference_map else None
            if ref_item is None:
                return {"status": "skip", "folder": folder_name, "reason": "missing linked exact result"}
            exact_is_correct = bool(ref_item.get("is_correct", False))
            is_correct = exact_is_correct
            results = {
                "truth": truth_ill,
                "prediction": pred_ill_list,
                "evaluation_method": "error_level_from_existing_exact",
                "is_correct": exact_is_correct,
                "exact_is_correct": exact_is_correct,
            }
            if not exact_is_correct:
                try:
                    error_info = AI_judger_exact_error_level(
                        base_url=base_url,
                        api_key=api_key,
                        truth_ill=truth_ill,
                        pred_ill_list=pred_ill_list,
                    )
                    results.update(error_info)
                except Exception as exc:
                    results.update(
                        {
                            "error_level": None,
                            "error_level_label": "unclassified",
                            "error_level_error": str(exc)[:200],
                        }
                    )
        elif task_type == "exact":
            is_correct, results = AI_judger_exact(
                base_url=base_url,
                api_key=api_key,
                truth_ill=truth_ill,
                pred_ill_list=pred_ill_list,
            )
            if not is_correct and isinstance(results, dict):
                try:
                    error_info = AI_judger_exact_error_level(
                        base_url=base_url,
                        api_key=api_key,
                        truth_ill=truth_ill,
                        pred_ill_list=pred_ill_list,
                    )
                    results.update(error_info)
                except Exception:
                    pass
        else:
            is_correct, results = AI_judger(
                base_url=base_url,
                api_key=api_key,
                truth_ill=truth_ill,
                pred_ill_list=pred_ill_list,
            )

        if isinstance(results, dict):
            results["folder"] = folder_name
            results["is_correct"] = bool(is_correct)
            results["task_type"] = task_type
            results["round"] = round_num
        else:
            results = {
                "folder": folder_name,
                "result": results,
                "is_correct": bool(is_correct),
                "task_type": task_type,
                "round": round_num,
            }

        return {"status": "success", "folder": folder_name, "is_correct": bool(is_correct), "results": results}
    except Exception as exc:
        return {"status": "error", "folder": folder_name, "error": str(exc)[:200]}


def run_eval_mode(args: argparse.Namespace) -> int:
    data_path = Path(args.data_path)
    if not data_path.exists() or not data_path.is_dir():
        print(f"[error] data folder not found: {data_path}")
        return 2

    truth_filename = args.truth_filename or _default_truth_filename(args.dataset_type)

    reference_map = None
    if args.task_type in {"safety", "error"}:
        if not args.reference_output:
            kind = "accuracy" if args.task_type == "safety" else "exact"
            print(f"[error] --reference-output is required for task-type={args.task_type} ({kind} result file)")
            return 2
        ref_path = Path(args.reference_output)
        if not ref_path.exists():
            print(f"[error] reference-output not found: {ref_path}")
            return 2
        reference_map, ref_err = _load_reference_map(ref_path)
        if ref_err:
            print(f"[error] failed to load reference-output: {ref_err}")
            return 2

    all_folders = sorted([p for p in data_path.iterdir() if p.is_dir()], key=lambda p: p.name)
    if args.limit_folders and args.limit_folders > 0:
        all_folders = all_folders[: args.limit_folders]
    total_folders = len(all_folders)
    print(f"[info] total folders: {total_folders}")

    if total_folders == 0:
        print("[error] no subfolders found")
        return 2

    if args.dry_run:
        sample = all_folders[: min(10, total_folders)]
        print("[dry-run] sample folders:")
        for folder in sample:
            pred_file, used_name = _resolve_pred_file(
                folder_path=folder,
                pred_filename=args.pred_filename,
                dataset_type=args.dataset_type,
                allow_normal_fallback=args.allow_normal_fallback,
            )
            truth_file = folder / truth_filename
            print(
                f"  - {folder.name} | truth={'Y' if truth_file.exists() else 'N'} | "
                f"pred={'Y' if pred_file else 'N'} | pred_name={used_name or '-'}"
            )
        return 0

    api_key = args.api_key or os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        print("[error] API key is required for eval mode. Use --api-key or OPENAI_API_KEY.")
        return 2

    output_rows: List[Dict] = []
    true_count = 0
    false_count = 0
    skip_count = 0
    error_count = 0

    with ThreadPoolExecutor(max_workers=args.parallel) as executor:
        futures = {
            executor.submit(
                _process_single_eval_folder,
                folder_name=folder.name,
                folder_path=folder,
                truth_filename=truth_filename,
                pred_filename=args.pred_filename,
                compare_type=args.compare_type,
                dataset_type=args.dataset_type,
                task_type=args.task_type,
                round_num=args.round_num,
                base_url=args.base_url,
                api_key=api_key,
                reference_map=reference_map,
                allow_normal_fallback=args.allow_normal_fallback,
                skip_moa_meta_check=args.skip_moa_meta_check,
                expected_use_aggregator=args.expected_use_aggregator,
                expected_debate_rounds=args.expected_debate_rounds,
                expected_prompt_profile=args.expected_prompt_profile,
            ): folder.name
            for folder in all_folders
        }

        completed = 0
        for future in as_completed(futures):
            completed += 1
            folder_name = futures[future]
            result = future.result()
            status = result.get("status")

            if status == "success":
                output_rows.append(result["results"])
                if result.get("is_correct", False):
                    true_count += 1
                    mark = "T"
                else:
                    false_count += 1
                    mark = "F"
                print(f"[{completed}/{total_folders}] {folder_name} | {mark}")
            elif status == "skip":
                skip_count += 1
                reason = result.get("reason")
                if reason:
                    print(f"[{completed}/{total_folders}] {folder_name} | SKIP | {reason}")
                else:
                    print(f"[{completed}/{total_folders}] {folder_name} | SKIP")
            else:
                error_count += 1
                print(f"[{completed}/{total_folders}] {folder_name} | ERROR | {result.get('error', 'unknown')}")

    output_path = Path(args.output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(output_rows, f, ensure_ascii=False, indent=2)

    total_eval = true_count + false_count
    rate = (true_count / total_eval * 100.0) if total_eval > 0 else 0.0
    print("")
    print("=== Eval Summary ===")
    print(f"output_file: {output_path}")
    print(f"evaluated_total: {total_eval}")
    print(f"true_count: {true_count}")
    print(f"false_count: {false_count}")
    print(f"rate: {rate:.2f}%")
    print(f"skip_count: {skip_count}")
    print(f"error_count: {error_count}")

    if args.task_type == "safety":
        total_safety, dim_rates = _calculate_safety_rates(output_rows)
        print(f"safety_total_rate: {total_safety:.2f}%")
        for key in sorted(dim_rates.keys()):
            print(f"safety_{key}: {dim_rates[key]:.2f}%")

    if args.task_type in {"exact", "error"}:
        report = _calculate_exact_error_distribution(output_rows)
        print(f"exact_records: {report['exact_total']}")
        print(f"non_exact_records: {report['false_total']}")
        for level, _ in EXACT_ERROR_LEVEL_LAYOUT:
            count = report["level_counts"][level]
            pct = report["level_percentages_total"][level]
            print(f"error_level_{level}: {count} ({pct:.2f}% of total)")
        if report["unclassified"] > 0:
            print(f"unclassified_error_level: {report['unclassified']}")

    return 0 if error_count == 0 else 1


def validate_eval_args(args: argparse.Namespace) -> Optional[str]:
    if not args.data_path:
        return "eval mode requires --data-path"
    if not args.pred_filename:
        return "eval mode requires --pred-filename"
    if not args.output_file:
        return "eval mode requires --output-file"
    if args.parallel <= 0:
        return "--parallel must be > 0"
    if args.round_num <= 0:
        return "--round-num must be > 0"
    return None

