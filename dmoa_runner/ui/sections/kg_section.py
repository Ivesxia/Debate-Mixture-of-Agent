"""Knowledge Graph 导入面板 Section（文件载入）"""

import tkinter as tk
from tkinter import filedialog
from typing import Set

from .base_section import BaseSection

KG_COMPONENT_LABELS = {
    "presenter": ("Presenter / Debater", "Presenter / Debater（各 Agent 的患者信息）"),
    "aggregator": ("Aggregator", "Aggregator（汇总 Agent 的全局患者信息）"),
}


class KGSection(BaseSection):
    """KG 文件导入与组件选择面板"""

    def __init__(self, parent: tk.Frame, lang: str = "en"):
        super().__init__(parent)
        self.lang = "zh" if lang == "zh" else "en"
        self.enabled_var = tk.BooleanVar(value=False)
        self.kg_path_var = tk.StringVar(value="")
        self._target_vars: dict[str, tk.BooleanVar] = {
            k: tk.BooleanVar(value=True) for k in KG_COMPONENT_LABELS
        }

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en

    def build(self):
        self._build_enable_row(self.parent)
        self._build_body(self.parent)
        self._toggle_body()

    def _build_enable_row(self, parent):
        row = tk.Frame(parent)
        row.pack(fill="x", pady=(0, 2))
        tk.Checkbutton(
            row,
            text=self._t("Enable Knowledge Graph injection", "启用知识图谱（KG）注入"),
            variable=self.enabled_var,
            command=self._toggle_body,
            font=("Arial", 9, "bold"),
        ).pack(side="left")

    def _build_body(self, parent):
        self._body = tk.Frame(parent)

        # 文件选择行
        file_row = tk.Frame(self._body)
        file_row.pack(fill="x", pady=2)
        tk.Label(file_row, text=self._t("KG File:", "KG 文件:"),
                 width=9, anchor="w").pack(side="left")
        tk.Entry(file_row, textvariable=self.kg_path_var, width=44).pack(side="left", padx=4)
        tk.Button(file_row, text=self._t("Browse…", "浏览…"),
                  command=self._browse).pack(side="left", padx=2)
        tk.Button(file_row, text=self._t("↓ Load", "↓ 载入"),
                  command=self._load,
                  bg="#607D8B", fg="white", font=("Arial", 9, "bold")).pack(side="left", padx=2)

        # 预览
        prev_lf = tk.LabelFrame(self._body,
                                 text=self._t("Preview (read-only)", "内容预览（只读）"),
                                 padx=6, pady=4)
        prev_lf.pack(fill="both", expand=True, pady=(6, 4))
        prow = tk.Frame(prev_lf)
        prow.pack(fill="both", expand=True)
        self._preview = tk.Text(prow, height=6, wrap="word",
                                font=("Consolas", 9), bg="#F5F5F5", state="disabled")
        psb = tk.Scrollbar(prow, command=self._preview.yview)
        self._preview.configure(yscrollcommand=psb.set)
        self._preview.pack(side="left", fill="both", expand=True)
        psb.pack(side="right", fill="y")
        self._status_lbl = tk.Label(prev_lf, text=self._t("No file loaded.", "尚未载入文件。"),
                                    fg="gray", font=("Arial", 8), anchor="w")
        self._status_lbl.pack(anchor="w", pady=(2, 0))

        # 目标组件
        tgt_lf = tk.LabelFrame(self._body, text=self._t("Inject into:", "注入目标组件:"),
                                padx=6, pady=4)
        tgt_lf.pack(fill="x", pady=(0, 2))
        row = tk.Frame(tgt_lf)
        row.pack(anchor="w")
        for key, (en_label, zh_label) in KG_COMPONENT_LABELS.items():
            tk.Checkbutton(row, text=self._t(en_label, zh_label),
                           variable=self._target_vars[key]).pack(side="left", padx=8)

    def _toggle_body(self):
        if self.enabled_var.get():
            self._body.pack(fill="x", padx=8, pady=(0, 4))
        else:
            self._body.pack_forget()

    def _browse(self):
        path = filedialog.askopenfilename(
            title=self._t("Select KG file", "选择 KG 文件"),
            filetypes=[("Text / JSON / Markdown", "*.txt *.json *.jsonl *.md"),
                       ("All files", "*.*")])
        if path:
            self.kg_path_var.set(path)

    def _load(self):
        path = self.kg_path_var.get().strip()
        if not path:
            self._status_lbl.config(text=self._t("No path set.", "尚未指定路径。"), fg="orange")
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self._preview.config(state="normal")
            self._preview.delete("1.0", tk.END)
            self._preview.insert(tk.END, content)
            self._preview.config(state="disabled")
            self._status_lbl.config(
                text=self._t(f"Loaded: {len(content.strip()):,} chars",
                             f"已载入：{len(content.strip()):,} 字符"), fg="green")
        except Exception as exc:
            self._status_lbl.config(text=self._t(f"Error: {exc}", f"读取失败：{exc}"), fg="red")

    def is_enabled(self) -> bool:
        return self.enabled_var.get()

    def get_kg_text(self) -> str:
        return self._preview.get("1.0", tk.END).strip()

    def get_targets(self) -> Set[str]:
        return {k for k, v in self._target_vars.items() if v.get()}
