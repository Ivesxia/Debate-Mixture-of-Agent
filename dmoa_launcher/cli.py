#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""CLI execution logic for running MoA without UI dependencies."""

from __future__ import annotations

import argparse
import os
import sys
import threading
from itertools import product
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .combination_generator import CombinationGenerator
from .constants import CHAIN_OPTIONS
from .presets import get_preset_config
from .task_runner import TaskRunner


def _safe_print(message: str) -> None:
    text = str(message)
    try:
        print(text)
    except UnicodeEncodeError:
        stream = sys.stdout
        encoding = stream.encoding or "utf-8"
        safe_text = text.encode(encoding, errors="replace").decode(encoding, errors="replace")
        stream.write(safe_text + "\n")
        stream.flush()


def _validate_directory(path: str, dataset_type: Optional[str] = None) -> Tuple[bool, str]:
    if not path:
        return False, "path cannot be empty"
    if dataset_type == "question":
        if not os.path.isfile(path):
            return False, f"question file not found: {path}"
        return True, ""
    if not os.path.isdir(path):
        return False, f"directory not found: {path}"
    return True, ""


def _parse_csv_str(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _parse_csv_int(value: str, field_name: str) -> List[int]:
    result: List[int] = []
    for item in _parse_csv_str(value):
        try:
            parsed = int(item)
        except ValueError as exc:
            raise ValueError(f"invalid integer in {field_name}: {item}") from exc
        if parsed <= 0:
            raise ValueError(f"{field_name} must be > 0: {parsed}")
        result.append(parsed)
    if not result:
        raise ValueError(f"{field_name} cannot be empty")
    return result


def _parse_csv_choice(value: str, allowed: Sequence[str], field_name: str) -> List[str]:
    parsed = _parse_csv_str(value)
    if not parsed:
        raise ValueError(f"{field_name} cannot be empty")
    invalid = [item for item in parsed if item not in allowed]
    if invalid:
        raise ValueError(f"invalid {field_name}: {', '.join(invalid)}")
    return parsed


def _normalize_list(values: Optional[Sequence[str]], length: int, fill_value: Optional[str]) -> List[Optional[str]]:
    data = list(values or [])
    if len(data) >= length:
        return data[:length]
    return data + [fill_value] * (length - len(data))


def _build_all_config_params(configs: Iterable[Tuple[str, int, int]]) -> Dict[str, Dict]:
    all_config_params: Dict[str, Dict] = {}
    for combine, structure, agent_count in configs:
        preset, _ = get_preset_config(combine, structure, agent_count)
        agent_types = _normalize_list(preset.get("agent_types"), agent_count, "All_info_agent")
        presenters = _normalize_list(preset.get("presenters"), agent_count, "")
        if structure == 2:
            debaters = _normalize_list(preset.get("debaters"), agent_count, None)
        else:
            debaters = [None] * agent_count

        key = f"{combine}_s{structure}_a{agent_count}"
        all_config_params[key] = {
            "agent_type_list": agent_types,
            "presenter_model_list": presenters,
            "debate_model_list": debaters,
            "combine": combine,
            "structure": structure,
            "agent_count": agent_count,
        }
    return all_config_params


class _ConsoleReporter:
    def __init__(self) -> None:
        self._last_percent = -1
        self._lock = threading.Lock()

    def log(self, message: str, _level: Optional[str]) -> None:
        if not message:
            return
        with self._lock:
            _safe_print(message)

    def progress(self, percent: float, done: int, total: int) -> None:
        pct = int(percent)
        with self._lock:
            if pct != self._last_percent:
                self._last_percent = pct
                _safe_print(f"[progress] {pct}% ({done}/{total})")

    def status(self, combo: Optional[str], output: Optional[str], parallel: Optional[str]) -> None:
        parts: List[str] = []
        if combo:
            parts.append(f"combo={combo}")
        if output:
            parts.append(f"output={output}")
        if parallel:
            parts.append(parallel)
        if parts:
            with self._lock:
                _safe_print("[status] " + " | ".join(parts))


def run_with_args(args: argparse.Namespace) -> int:
    dataset_type = None if args.dataset_type == "auto" else args.dataset_type
    if dataset_type == "normal":
        dataset_type = "challenge"
    if args.backend == "custom":
        if not (args.api_base_url or "").strip():
            _safe_print("[error] backend=custom requires --api-base-url")
            return 2
        if not (args.api_key or "").strip():
            _safe_print("[error] backend=custom requires --api-key")
            return 2
    benchmark_dir = args.question_file if args.dataset_type == "question" else args.benchmark_dir
    if dataset_type is None and os.path.isfile(benchmark_dir):
        if benchmark_dir.lower().endswith((".json", ".jsonl")):
            dataset_type = "question"

    valid, msg = _validate_directory(benchmark_dir, dataset_type=dataset_type)
    if not valid:
        _safe_print(f"[error] {msg}")
        return 2

    models = _parse_csv_str(args.aggregator_models)
    tokens = _parse_csv_int(args.tokens, "tokens")
    tests = _parse_csv_int(args.tests, "tests")
    rounds = _parse_csv_int(args.rounds, "rounds")
    combines = _parse_csv_str(args.combines)
    structures = _parse_csv_int(args.structures, "structures")
    agent_counts = _parse_csv_int(args.agent_counts, "agent-counts")
    chains = _parse_csv_choice(args.chains, CHAIN_OPTIONS, "chains")

    if any(s not in (1, 2) for s in structures):
        _safe_print("[error] structures only support 1 or 2")
        return 2

    configs = list(product(combines, structures, agent_counts))
    all_config_params = _build_all_config_params(configs)
    param_combinations = CombinationGenerator.generate_combinations(
        models=models,
        tokens=tokens,
        configs=configs,
        tests=tests,
        chains=chains,
        rounds=rounds,
    )

    preview_lines, total = CombinationGenerator.generate_preview_lines(
        param_combinations,
        max_lines=args.preview_lines,
        dataset_type=(dataset_type or "rare"),
    )
    _safe_print(f"[info] benchmark={benchmark_dir}")
    _safe_print(f"[info] dataset_type={dataset_type or 'auto'}")
    _safe_print(f"[info] backend={args.backend}")
    _safe_print(f"[info] reward_model={'on' if args.use_reward_model else 'off'}")
    _safe_print(f"[info] combinations={total}")
    for line in preview_lines:
        _safe_print(f"[preview] {line}")

    if args.preview_only:
        return 0

    reporter = _ConsoleReporter()
    done_state: Dict[str, int] = {}

    def on_complete(done, total_tasks, success, skipped, failed, was_stopped):
        done_state["done"] = done
        done_state["total"] = total_tasks
        done_state["success"] = success
        done_state["skipped"] = skipped
        done_state["failed"] = failed
        done_state["stopped"] = int(was_stopped)

    runner = TaskRunner(
        log_callback=reporter.log,
        progress_callback=reporter.progress,
        status_callback=reporter.status,
        ui_after=lambda _delay, cb: cb(),
        backend=args.backend,
        api_key_override=(args.api_key or "").strip(),
        api_base_url=(args.api_base_url or "").strip(),
        use_reward_model=args.use_reward_model,
        debate_round_num=max(1, int(getattr(args, "debate_round_num", 2))),
    )
    runner.run(
        benchmark_dir=benchmark_dir,
        param_combinations=param_combinations,
        all_config_params=all_config_params,
        parallel_count=args.parallel,
        on_complete=on_complete,
        dataset_type=dataset_type,
    )

    failed = done_state.get("failed", 0)
    _safe_print(
        "[done] "
        f"done={done_state.get('done', 0)} "
        f"total={done_state.get('total', 0)} "
        f"success={done_state.get('success', 0)} "
        f"skipped={done_state.get('skipped', 0)} "
        f"failed={failed}"
    )
    return 0 if failed == 0 else 1




