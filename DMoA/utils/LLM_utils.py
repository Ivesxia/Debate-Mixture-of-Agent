import json
import os
from typing import Any, Dict, List, Optional

import tiktoken

# 写入到 model2max_context.json 文件
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, 'model2max_context.json'), 'r', encoding='utf-8') as f:
    model2max_context=json.load(f)


# 成本按每百万 token 估算；各 backend 可使用各自账单币种。
MODEL_PRICING: Dict[str, Dict[str, Dict[str, Any]]] = {
    "openai": {
        "gpt-4o": {"input_per_million": 2.5, "output_per_million": 10.0},
        "gpt-4o-mini": {"input_per_million": 0.15, "output_per_million": 0.6},
        "gpt-4-turbo": {"input_per_million": 10.0, "output_per_million": 30.0},
        "gpt-4": {"input_per_million": 30.0, "output_per_million": 60.0},
        "gpt-4-0314": {"input_per_million": 30.0, "output_per_million": 60.0},
        "gpt-3.5-turbo": {"input_per_million": 0.5, "output_per_million": 1.5},
        "gpt-3.5-turbo-0301": {"input_per_million": 1.5, "output_per_million": 2.0},
    },
    "uiui": {
        "gpt-4o": {"input_per_million": 2.5, "output_per_million": 10.0},
        "gpt-4o-mini": {"input_per_million": 0.15, "output_per_million": 0.6},
        "gpt-4-turbo": {"input_per_million": 10.0, "output_per_million": 30.0},
        "gpt-4": {"input_per_million": 30.0, "output_per_million": 60.0},
        "gpt-4-0314": {"input_per_million": 30.0, "output_per_million": 60.0},
        "gpt-3.5-turbo": {"input_per_million": 0.5, "output_per_million": 1.5},
        "gpt-3.5-turbo-0301": {"input_per_million": 1.5, "output_per_million": 2.0},
        # Qwen2.5 定价（单位：CNY / 百万tokens）
        "Qwen/Qwen2.5-72B-Instruct": {"input_per_million": 4.0, "output_per_million": 12.0, "currency": "CNY"},
        "Qwen/Qwen2.5-72b-instruct": {"input_per_million": 4.0, "output_per_million": 12.0, "currency": "CNY"},
        "Qwen/Qwen2.5-32B-Instruct": {"input_per_million": 2.0, "output_per_million": 6.0, "currency": "CNY"},
        "Qwen/Qwen2.5-32b-instruct": {"input_per_million": 2.0, "output_per_million": 6.0, "currency": "CNY"},
    },
    "siliconflow": {
        # Qwen2.5 定价（单位：CNY / 百万tokens）
        "Qwen/Qwen2.5-72B-Instruct": {"input_per_million": 4.0, "output_per_million": 12.0},
        "Qwen/Qwen2.5-72b-instruct": {"input_per_million": 4.0, "output_per_million": 12.0},
        "Qwen/Qwen2.5-32B-Instruct": {"input_per_million": 2.0, "output_per_million": 6.0},
        "Qwen/Qwen2.5-32b-instruct": {"input_per_million": 2.0, "output_per_million": 6.0},
    },
    "alibaba": {
        # 阿里 DashScope 计价（单位：CNY / 百万tokens）
        "Qwen/Qwen2.5-72B-Instruct": {"input_per_million": 4.0, "output_per_million": 12.0},
        "Qwen/Qwen2.5-72b-instruct": {"input_per_million": 4.0, "output_per_million": 12.0},
        "qwen2.5-72b-instruct": {"input_per_million": 4.0, "output_per_million": 12.0},
        "Qwen/Qwen2.5-32B-Instruct": {"input_per_million": 2.0, "output_per_million": 6.0},
        "Qwen/Qwen2.5-32b-instruct": {"input_per_million": 2.0, "output_per_million": 6.0},
        "qwen2.5-32b-instruct": {"input_per_million": 2.0, "output_per_million": 6.0},
    },
}

BACKEND_COST_CURRENCY: Dict[str, str] = {
    "openai": "USD",
    "uiui": "USD",
    "siliconflow": "CNY",
    "alibaba": "CNY",
}

class OutOfQuotaException(Exception):
    "Raised when the key exceeded the current quota"
    def __init__(self, key, cause=None):
        super().__init__(f"No quota for key: {key}")
        self.key = key
        self.cause = cause

    def __str__(self):
        if self.cause:
            return f"{super().__str__()}. Caused by {self.cause}"
        else:
            return super().__str__()

class AccessTerminatedException(Exception):
    "Raised when the key has been terminated"
    def __init__(self, key, cause=None):
        super().__init__(f"Access terminated key: {key}")
        self.key = key
        self.cause = cause

    def __str__(self):
        if self.cause:
            return f"{super().__str__()}. Caused by {self.cause}"
        else:
            return super().__str__()

def num_tokens_from_string(string: str, model_name: str) -> int:
    """Returns the number of tokens in a text string."""
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    num_tokens = len(encoding.encode(string))
    return num_tokens


def get_model_pricing_info(model_name: str, backend: Optional[str]) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    backend_key = backend or ""
    backend_prices = MODEL_PRICING.get(backend_key, {})
    if model_name in backend_prices:
        pricing = backend_prices[model_name]
        currency = pricing.get("currency") if isinstance(pricing, dict) else None
        if not currency:
            currency = BACKEND_COST_CURRENCY.get(backend_key, "USD")
        return pricing, currency
    openai_pricing = MODEL_PRICING.get("openai", {}).get(model_name)
    if openai_pricing:
        currency = openai_pricing.get("currency") if isinstance(openai_pricing, dict) else None
        if not currency:
            currency = BACKEND_COST_CURRENCY.get("openai", "USD")
        return openai_pricing, currency
    return None, None


def get_model_pricing(model_name: str, backend: Optional[str]) -> Optional[Dict[str, Any]]:
    pricing, _ = get_model_pricing_info(model_name, backend)
    return pricing


def get_model_cost_currency(model_name: str, backend: Optional[str]) -> Optional[str]:
    _, currency = get_model_pricing_info(model_name, backend)
    return currency


def estimate_cost_usd(
    model_name: str,
    backend: Optional[str],
    prompt_tokens: int,
    completion_tokens: int
) -> Optional[float]:
    pricing = get_model_pricing(model_name, backend)
    if not pricing:
        return None

    input_rate = pricing.get("input_per_million")
    output_rate = pricing.get("output_per_million")
    if input_rate is None or output_rate is None:
        return None

    cost = (
        (prompt_tokens * input_rate) / 1_000_000
        + (completion_tokens * output_rate) / 1_000_000
    )
    return round(cost, 8)


def _read_usage_field(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def extract_usage_summary(
    response: Any,
    model_name: str,
    backend: Optional[str],
    agent_name: Optional[str] = None
) -> Dict[str, Any]:
    usage = _read_usage_field(response, "usage")

    if usage is None:
        return {
            "agent_name": agent_name,
            "model_name": model_name,
            "backend": backend,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "cached_tokens": 0,
            "reasoning_tokens": 0,
            "estimated_cost_usd": None,
            "pricing_known": False,
            "cost_currency": None,
        }

    prompt_tokens = int(_read_usage_field(usage, "prompt_tokens", 0) or 0)
    completion_tokens = int(_read_usage_field(usage, "completion_tokens", 0) or 0)
    total_tokens = int(
        _read_usage_field(usage, "total_tokens", prompt_tokens + completion_tokens)
        or (prompt_tokens + completion_tokens)
    )

    prompt_details = _read_usage_field(usage, "prompt_tokens_details", {})
    completion_details = _read_usage_field(usage, "completion_tokens_details", {})
    cached_tokens = int(_read_usage_field(prompt_details, "cached_tokens", 0) or 0)
    reasoning_tokens = int(_read_usage_field(completion_details, "reasoning_tokens", 0) or 0)

    estimated_cost_usd = estimate_cost_usd(
        model_name=model_name,
        backend=backend,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )
    pricing_known = estimated_cost_usd is not None
    cost_currency = get_model_cost_currency(model_name=model_name, backend=backend) if pricing_known else None

    return {
        "agent_name": agent_name,
        "model_name": model_name,
        "backend": backend,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cached_tokens": cached_tokens,
        "reasoning_tokens": reasoning_tokens,
        "estimated_cost_usd": estimated_cost_usd,
        "pricing_known": pricing_known,
        "cost_currency": cost_currency,
    }


def aggregate_usage_summaries(
    summaries: List[Dict[str, Any]],
    label: Optional[str] = None
) -> Dict[str, Any]:
    valid_summaries = [summary for summary in summaries if summary]
    total_prompt_tokens = sum(int(summary.get("prompt_tokens", 0) or 0) for summary in valid_summaries)
    total_completion_tokens = sum(int(summary.get("completion_tokens", 0) or 0) for summary in valid_summaries)
    total_tokens = sum(int(summary.get("total_tokens", 0) or 0) for summary in valid_summaries)
    cached_tokens = sum(int(summary.get("cached_tokens", 0) or 0) for summary in valid_summaries)
    reasoning_tokens = sum(int(summary.get("reasoning_tokens", 0) or 0) for summary in valid_summaries)

    known_costs = [
        float(summary["estimated_cost_usd"])
        for summary in valid_summaries
        if summary.get("estimated_cost_usd") is not None
    ]
    unknown_pricing_models = sorted({
        summary.get("model_name")
        for summary in valid_summaries
        if not summary.get("pricing_known", False) and summary.get("model_name")
    })
    known_currencies = sorted({
        summary.get("cost_currency")
        for summary in valid_summaries
        if summary.get("estimated_cost_usd") is not None and summary.get("cost_currency")
    })
    if len(known_currencies) == 1:
        cost_currency = known_currencies[0]
    elif len(known_currencies) > 1:
        cost_currency = "MIXED"
    else:
        cost_currency = None

    estimated_cost_usd = round(sum(known_costs), 8) if known_costs else None
    request_count = sum(int(summary.get("request_count", 1) or 0) for summary in valid_summaries)
    priced_request_count = sum(
        int(summary.get("priced_request_count", 1 if summary.get("pricing_known", False) else 0) or 0)
        for summary in valid_summaries
    )
    unknown_pricing_request_count = max(request_count - priced_request_count, 0)

    return {
        "label": label,
        "request_count": request_count,
        "priced_request_count": priced_request_count,
        "unknown_pricing_request_count": unknown_pricing_request_count,
        "pricing_complete": request_count > 0 and unknown_pricing_request_count == 0,
        "prompt_tokens": total_prompt_tokens,
        "completion_tokens": total_completion_tokens,
        "total_tokens": total_tokens,
        "cached_tokens": cached_tokens,
        "reasoning_tokens": reasoning_tokens,
        "estimated_cost_usd": estimated_cost_usd,
        "cost_currency": cost_currency,
        "unknown_pricing_models": unknown_pricing_models,
        "components": valid_summaries,
    }


