"""记忆管理器：保存/加载每次诊断运行的记录"""

import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional

MEMORY_FILE = "dmoa_memory.json"


class MemoryManager:
    def __init__(self, path: str = MEMORY_FILE):
        self.path = path
        self._ensure_file()

    # ── 内部 I/O ──────────────────────────────────────────────────────
    def _ensure_file(self):
        if not os.path.exists(self.path):
            self._write({"version": 1, "entries": []})

    def _read(self) -> Dict:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"version": 1, "entries": []}

    def _write(self, data: Dict):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── CRUD ──────────────────────────────────────────────────────────
    def load_all(self) -> List[Dict]:
        return self._read().get("entries", [])

    def save_entry(
        self,
        label: str,
        dataset: str,
        dataset_type: str,
        stats: Dict,
        param_combos: List[str],
        log_content: str,
    ) -> str:
        entry_id = str(uuid.uuid4())
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            "id": entry_id,
            "timestamp": timestamp,
            "label": label,
            "dataset": dataset,
            "dataset_type": dataset_type,
            "stats": stats,
            "param_combos": param_combos,
            "log_content": log_content,
            "cached_summary": None,
        }
        data = self._read()
        data["entries"].insert(0, entry)  # newest first
        self._write(data)
        return entry_id

    def delete_entry(self, entry_id: str):
        data = self._read()
        data["entries"] = [e for e in data["entries"] if e["id"] != entry_id]
        self._write(data)

    def clear_all(self):
        self._write({"version": 1, "entries": []})

    def update_summary(self, entry_id: str, summary: str):
        data = self._read()
        for e in data["entries"]:
            if e["id"] == entry_id:
                e["cached_summary"] = summary
                break
        self._write(data)

    # ── LLM 归纳 ──────────────────────────────────────────────────────
    @staticmethod
    def summarize(
        entry: Dict,
        model: str,
        api_key: str,
        backend: str,
        api_base_url: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> str:
        """调用 OpenAI 兼容接口对记忆内容进行归纳。"""
        from openai import OpenAI

        _BASE_URLS = {
            "openai": "https://api.openai.com/v1",
            "siliconflow": "https://api.siliconflow.cn/v1",
            "uiui": "https://api.uiuiapi.com/v1",
            "alibaba": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        }
        base_url = (api_base_url or "").strip() or _BASE_URLS.get(backend, "https://api.openai.com/v1")
        client = OpenAI(api_key=api_key, base_url=base_url)
        prompt = _build_summary_prompt(entry)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return resp.choices[0].message.content.strip()


# ── 辅助 ──────────────────────────────────────────────────────────────
def _build_summary_prompt(entry: Dict) -> str:
    stats = entry.get("stats", {})
    lines = [
        "以下是一次 Debate-Mixture-of-Agents 诊断运行的完整记录，请用中文进行简洁归纳（300字以内），"
        "重点说明参数配置、运行结果与值得注意的异常。",
        "",
        f"时间：{entry.get('timestamp', '')}",
        f"数据集：{entry.get('dataset', '')}（{entry.get('dataset_type', '')}）",
        "参数组合：",
    ]
    for combo in entry.get("param_combos", []):
        lines.append(f"  · {combo}")
    lines += [
        f"统计：总={stats.get('total', 0)}  成功={stats.get('success', 0)}"
        f"  跳过={stats.get('skipped', 0)}  失败={stats.get('failed', 0)}",
        "",
        "运行日志（前 3000 字）：",
        entry.get("log_content", "")[:3000],
    ]
    return "\n".join(lines)


def build_entry_label(stats: Dict, param_combos: List[str], timestamp: str) -> str:
    """构造显示在列表中的简短标签。"""
    s = stats
    combo_short = param_combos[0][:50] + ("…" if len(param_combos[0]) > 50 else "") if param_combos else "-"
    return (
        f"{timestamp}  |  {combo_short}"
        f"  |  ✅{s.get('success',0)} ⏭{s.get('skipped',0)} ❌{s.get('failed',0)} / {s.get('total',0)}"
    )
