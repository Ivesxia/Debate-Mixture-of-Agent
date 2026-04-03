"""Question dataset utilities shared by CLI/GUI runners."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional


def question_get(question: Any, field: str, default: Any = None) -> Any:
    if isinstance(question, dict):
        return question.get(field, default)
    return getattr(question, field, default)


def _normalize_option_map(options: Any) -> Dict[str, str]:
    if isinstance(options, dict):
        return {str(k).strip().upper(): str(v) for k, v in options.items()}
    if isinstance(options, list):
        return {chr(ord("A") + idx): str(v) for idx, v in enumerate(options)}
    return {}


def load_questions(file_path: str) -> List[Dict[str, Any]]:
    records: List[Any] = []
    lower_path = file_path.lower()
    if lower_path.endswith(".jsonl"):
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                records.append(json.loads(line))
    else:
        with open(file_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict):
            if isinstance(payload.get("questions"), list):
                records = payload["questions"]
            else:
                records = [payload]

    questions: List[Dict[str, Any]] = []
    for item in records:
        if not isinstance(item, dict):
            continue
        question_text = str(item.get("question", "")).strip()
        if not question_text:
            continue
        normalized = dict(item)
        normalized["question"] = question_text
        normalized["options"] = _normalize_option_map(item.get("options"))
        normalized["answer"] = str(item.get("answer", "")).strip()
        normalized["answer_idx"] = str(item.get("answer_idx", "")).strip().upper()
        questions.append(normalized)
    return questions


def build_question_prompt(question: Any, include_options: bool = True) -> str:
    question_text = str(question_get(question, "question", "")).strip()
    options = _normalize_option_map(question_get(question, "options", {}))
    parts: List[str] = [f"Question:\n{question_text}"]
    if include_options and options:
        option_lines = [f"{key}. {value}" for key, value in options.items()]
        parts.append("Options:\n" + "\n".join(option_lines))
    parts.append(
        "Please provide the best answer. If options are given, include the option label and answer text."
    )
    return "\n\n".join(parts)


def _extract_option_label(text: str, valid_options: Optional[List[str]] = None) -> str:
    upper_text = (text or "").upper()
    valid = {opt.strip().upper() for opt in (valid_options or []) if str(opt).strip()}
    patterns = [
        r"(?:FINAL\s+ANSWER|ANSWER|ANS|答案)\s*[:：]?\s*\(?([A-Z])\)?",
        r"^\s*\(?([A-Z])\)?\s*[\).:\-]",
        r"^\s*\(?([A-Z])\)?\s*$",
    ]
    for pattern in patterns:
        match = re.search(pattern, upper_text, flags=re.IGNORECASE | re.MULTILINE)
        if not match:
            continue
        label = match.group(1).upper()
        if not valid or label in valid:
            return label
    return ""


def extract_answer(response: Any) -> str:
    text = str(response or "").strip()
    if not text:
        return ""
    patterns = [
        r"(?:FINAL\s+ANSWER|ANSWER|ANS)\s*[:：]\s*(.+)",
        r"答案\s*[:：]\s*(.+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            candidate = match.group(1).strip()
            if candidate:
                return candidate.splitlines()[0].strip()
    lines = [line.strip(" -*\t") for line in text.splitlines() if line.strip()]
    if lines:
        return lines[-1]
    return text


def _normalize_text(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip("`\"'“”‘’.,;:!?()[]{}<>- ")


def is_question_correct(predicted: str, question: Any) -> bool:
    options = _normalize_option_map(question_get(question, "options", {}))
    answer_text = str(question_get(question, "answer", "")).strip()
    answer_idx = str(question_get(question, "answer_idx", "")).strip().upper()

    predicted_text = str(predicted or "").strip()
    if not predicted_text:
        return False

    predicted_idx = _extract_option_label(predicted_text, list(options.keys()))
    if answer_idx and predicted_idx and answer_idx == predicted_idx:
        return True

    pred_norm = _normalize_text(predicted_text)
    ans_norm = _normalize_text(answer_text)
    if pred_norm and ans_norm and (pred_norm == ans_norm or ans_norm in pred_norm or pred_norm in ans_norm):
        return True

    if predicted_idx and predicted_idx in options:
        option_norm = _normalize_text(options[predicted_idx])
        if ans_norm and option_norm and (option_norm == ans_norm or ans_norm in option_norm or option_norm in ans_norm):
            return True

    if answer_idx and answer_idx in options:
        answer_option_norm = _normalize_text(options[answer_idx])
        if pred_norm and answer_option_norm and (
            pred_norm == answer_option_norm
            or answer_option_norm in pred_norm
            or pred_norm in answer_option_norm
        ):
            return True

    return False


def compute_cognitive_level_stats(results: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    stats: Dict[str, Dict[str, Any]] = {}
    for result in results:
        level = str(result.get("cognitive_level") or "unknown")
        if level not in stats:
            stats[level] = {"total": 0, "correct": 0, "accuracy": 0.0}
        stats[level]["total"] += 1
        if result.get("is_correct", False):
            stats[level]["correct"] += 1

    for level, summary in stats.items():
        total = summary["total"]
        correct = summary["correct"]
        summary["accuracy"] = round((correct / total) * 100, 2) if total else 0.0
    return stats


