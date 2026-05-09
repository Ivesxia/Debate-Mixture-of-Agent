"""病人信息手动输入面板 Section

只处理手动输入单条病例 + AI 自动拆分。
文件批量加载由主窗口的 DirSection + 病例导航栏统一处理。
"""

import json
import threading
import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict, Optional

from ...config.constants import AGGREGATOR_MODELS
from .base_section import BaseSection


_SPLIT_FIELDS = [
    "Basic Information",
    "Physical Examination",
    "Past Medical History",
    "Clinical Presentation",
    "Initial Test Results",
    "Further Diagnostic Tests",
]

_SPLIT_PROMPT = """\
You are a medical information organizer. Given the patient case description below, \
extract and organize it into exactly these 6 JSON fields. \
Return ONLY valid JSON, no extra text.

Fields:
- "Basic Information": age, sex, chief complaint, onset
- "Physical Examination": vital signs, physical exam findings
- "Past Medical History": previous diagnoses, surgeries, medications, allergies
- "Clinical Presentation": history of present illness, symptom progression
- "Initial Test Results": CBC, CMP, ECG, basic imaging, urine, etc.
- "Further Diagnostic Tests": CT, MRI, biopsy, cultures, specialized tests

If information for a field is absent, use "".

Patient information:
{text}

Return JSON:
{{
  "Basic Information": "...",
  "Physical Examination": "...",
  "Past Medical History": "...",
  "Clinical Presentation": "...",
  "Initial Test Results": "...",
  "Further Diagnostic Tests": "..."
}}"""


class PatientInputSection(BaseSection):
    """单条病例手动输入"""

    def __init__(
        self,
        parent: tk.Frame,
        lang: str = "en",
        get_api_config: Optional[Callable[[], Dict]] = None,
    ):
        super().__init__(parent)
        self.lang = "zh" if lang == "zh" else "en"
        self._get_api_config = get_api_config

        # enable state — driven programmatically by mode buttons
        self.enabled_var = tk.BooleanVar(value=False)

        self._split_model_var = tk.StringVar(
            value=AGGREGATOR_MODELS[0] if AGGREGATOR_MODELS else "gpt-4o"
        )
        self._split_result: Optional[Dict[str, str]] = None

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en

    # ── 构建 ──────────────────────────────────────────────────────────
    def build(self):
        self._body = tk.Frame(self.parent)
        self._build_manual_panel(self._body)

    def _toggle_body(self):
        if self.enabled_var.get():
            self._body.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        else:
            self._body.pack_forget()

    # ── 手动输入面板 ──────────────────────────────────────────────────
    def _build_manual_panel(self, parent: tk.Frame):
        input_lf = tk.LabelFrame(
            parent,
            text=self._t(
                "Patient Information  (type or paste all info here)",
                "病人信息  （在此输入或粘贴所有信息）",
            ),
            padx=6, pady=4,
        )
        input_lf.pack(fill="both", expand=True, pady=(0, 6))

        tool_row = tk.Frame(input_lf)
        tool_row.pack(fill="x", pady=(0, 4))
        tk.Button(tool_row, text=self._t("🗑 Clear", "🗑 清空"),
                  command=self._clear).pack(side="left", padx=2)
        tk.Button(tool_row, text=self._t("📋 Paste", "📋 粘贴"),
                  command=self._paste).pack(side="left", padx=2)
        self._char_lbl = tk.Label(tool_row, text="0 chars", fg="gray", font=("Arial", 8))
        self._char_lbl.pack(side="right", padx=4)

        text_row = tk.Frame(input_lf)
        text_row.pack(fill="both", expand=True)
        self._text = tk.Text(
            text_row, wrap="word", height=10,
            font=("Arial", 10), bg="#FFFDE7",
            insertbackground="#333333",
        )
        sb = tk.Scrollbar(text_row, command=self._text.yview)
        self._text.configure(yscrollcommand=sb.set)
        self._text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self._text.bind("<KeyRelease>", self._on_text_change)

        # AI 拆分
        split_lf = tk.LabelFrame(
            parent,
            text=self._t(
                "🤖 AI Auto-split  (uses backend / API key from Parameters)",
                "🤖 AI 自动拆分  （使用「基本参数」中的后端 / API Key）",
            ),
            padx=8, pady=6,
        )
        split_lf.pack(fill="x", pady=(0, 4))

        split_row = tk.Frame(split_lf)
        split_row.pack(fill="x")
        tk.Label(split_row, text=self._t("Model:", "模型:"),
                 font=("Arial", 9, "bold")).pack(side="left")
        ttk.Combobox(split_row, textvariable=self._split_model_var,
                     values=AGGREGATOR_MODELS, width=24).pack(side="left", padx=6)
        self._split_btn = tk.Button(
            split_row,
            text=self._t("✂  Split with AI", "✂  AI 自动拆分"),
            command=self._do_split,
            bg="#1565C0", fg="white", font=("Arial", 9, "bold"),
        )
        self._split_btn.pack(side="left", padx=6)
        self._split_status = tk.Label(
            split_row,
            text=self._t("● Not split yet — agents will each receive the full text.",
                         "● 尚未拆分 — 各 Agent 将收到完整文本。"),
            fg="gray", font=("Arial", 8),
        )
        self._split_status.pack(side="left", padx=6)

        self._split_preview_frame = tk.Frame(split_lf)
        self._split_preview_lbl = tk.Label(
            self._split_preview_frame,
            text="", fg="#1B5E20", font=("Arial", 8), anchor="w", justify="left",
        )
        self._split_preview_lbl.pack(anchor="w")
        tk.Button(
            self._split_preview_frame,
            text=self._t("✖ Clear split (use raw text)", "✖ 清除拆分（使用原始文本）"),
            command=self._clear_split,
            font=("Arial", 8), fg="#B71C1C",
        ).pack(anchor="w", pady=(2, 0))

    # ── 手动输入操作 ──────────────────────────────────────────────────
    def _clear(self):
        self._text.delete("1.0", tk.END)
        self._char_lbl.config(text="0 chars")
        self._clear_split()

    def _paste(self):
        try:
            self._text.insert(tk.INSERT, self._text.clipboard_get())
            self._on_text_change()
        except tk.TclError:
            pass

    def _on_text_change(self, _=None):
        n = len(self._text.get("1.0", tk.END).strip())
        self._char_lbl.config(text=f"{n:,} chars")
        if self._split_result:
            self._clear_split()

    # ── AI 拆分 ───────────────────────────────────────────────────────
    def _do_split(self):
        raw = self.get_raw_text()
        if not raw:
            self._split_status.config(
                text=self._t("⚠ No text to split.", "⚠ 没有可拆分的文本。"), fg="orange")
            return
        if self._get_api_config is None:
            self._split_status.config(
                text=self._t("⚠ API config not available.", "⚠ 无法获取 API 配置。"), fg="red")
            return
        cfg = self._get_api_config()
        api_key  = cfg.get("api_key", "").strip()
        backend  = cfg.get("backend", "openai")
        base_url = cfg.get("api_base_url", "").strip() or None
        model    = self._split_model_var.get().strip()
        if not api_key:
            self._split_status.config(
                text=self._t("⚠ API key is empty (set in Parameters).",
                             "⚠ API Key 为空（请在「基本参数」中填写）。"), fg="red")
            return
        self._split_btn.config(state="disabled")
        self._split_status.config(
            text=self._t("⏳ Splitting…", "⏳ 正在拆分，请稍候…"), fg="#1565C0")
        self._split_preview_frame.pack_forget()

        def worker():
            try:
                result = _call_split_api(raw, model, api_key, backend, base_url)
                self._text.after(0, lambda: self._on_split_done(result))
            except Exception as exc:
                self._text.after(0, lambda: self._on_split_error(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_split_done(self, result: Dict[str, str]):
        self._split_result = result
        self._split_btn.config(state="normal")
        filled = [(k, v) for k, v in result.items() if v.strip()]
        summary = "  |  ".join(f"{k}: {len(v):,} chars" for k, v in filled)
        self._split_status.config(
            text=self._t(f"✅ Split done — {len(filled)}/6 fields filled",
                         f"✅ 拆分完成 — {len(filled)}/6 个字段有内容"),
            fg="#2E7D32",
        )
        self._split_preview_lbl.config(text=summary)
        self._split_preview_frame.pack(fill="x", pady=(4, 0))

    def _on_split_error(self, msg: str):
        self._split_btn.config(state="normal")
        self._split_status.config(
            text=self._t(f"❌ Split failed: {msg[:80]}", f"❌ 拆分失败: {msg[:80]}"),
            fg="red")

    def _clear_split(self):
        self._split_result = None
        self._split_preview_frame.pack_forget()
        self._split_status.config(
            text=self._t("● Not split — agents will each receive the full text.",
                         "● 尚未拆分 — 各 Agent 将收到完整文本。"),
            fg="gray")

    # ── 对外接口 ──────────────────────────────────────────────────────
    def is_enabled(self) -> bool:
        return self.enabled_var.get()

    def get_raw_text(self) -> str:
        return self._text.get("1.0", tk.END).strip()

    def get_patient_info(self) -> Dict:
        if self._split_result:
            return {k: v for k, v in self._split_result.items() if v.strip()}
        raw = self.get_raw_text()
        return {"_raw": raw} if raw else {}


# ── API 调用 ───────────────────────────────────────────────────────────────
_BASE_URLS = {
    "openai":      "https://api.openai.com/v1",
    "siliconflow": "https://api.siliconflow.cn/v1",
    "uiui":        "https://api.uiuiapi.com/v1",
    "alibaba":     "https://dashscope.aliyuncs.com/compatible-mode/v1",
}


def _call_split_api(
    raw_text: str,
    model: str,
    api_key: str,
    backend: str,
    api_base_url: Optional[str],
) -> Dict[str, str]:
    from openai import OpenAI
    base_url = api_base_url or _BASE_URLS.get(backend, "https://api.openai.com/v1")
    client = OpenAI(api_key=api_key, base_url=base_url)
    prompt = _SPLIT_PROMPT.format(text=raw_text)
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
        temperature=0.2,
    )
    text = resp.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    data = json.loads(text)
    return {f: str(data.get(f, "")) for f in _SPLIT_FIELDS}
