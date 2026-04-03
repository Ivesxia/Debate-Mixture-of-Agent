"""目录选择 Section"""

import tkinter as tk
from tkinter import filedialog
from typing import Optional

from ...config.constants import DEFAULT_BENCHMARK_DIR, DEFAULT_CHALLENGE_DIR, DEFAULT_QUESTION_FILE
from .base_section import BaseSection


class DirSection(BaseSection):
    """数据目录选择区域"""
    
    def __init__(self, parent: tk.Frame, on_change_callback: Optional[callable] = None, lang: str = "en"):
        super().__init__(parent)
        self.lang = "zh" if lang == "zh" else "en"
        self.benchmark_dir_var = tk.StringVar(value=DEFAULT_BENCHMARK_DIR)
        self.dataset_type_var = tk.StringVar(value="rare")
        self.on_change_callback = on_change_callback

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en
    
    def build(self):
        """构建 UI"""
        content = self.parent

        type_row = tk.Frame(content)
        type_row.pack(fill="x", pady=5)
        tk.Label(type_row, text=self._t("dataset:", "dataset:")).pack(side="left")
        tk.OptionMenu(type_row, self.dataset_type_var, "rare", "normal", "question", command=self._on_type_change).pack(side="left", padx=10)

        dir_row = tk.Frame(content)
        dir_row.pack(fill="x", pady=5)
        
        tk.Label(dir_row, text=self._t("benchmark_dir:", "benchmark_dir:")).pack(side="left")
        tk.Entry(
            dir_row,
            textvariable=self.benchmark_dir_var,
            width=50
        ).pack(side="left", padx=10)
        tk.Button(
            dir_row,
            text=self._t("Browse...", "浏览..."),
            command=self._browse_dir
        ).pack(side="left")

    def _browse_dir(self):
        """浏览目录/文件"""
        if self.dataset_type_var.get().strip() == "question":
            d = filedialog.askopenfilename(
                title=self._t("Select question file", "选择问题文件"),
                filetypes=[
                    ("JSONL", "*.jsonl"),
                    ("JSON", "*.json"),
                    (self._t("All files", "所有文件"), "*.*"),
                ]
            )
        else:
            d = filedialog.askdirectory()
        if d:
            self.benchmark_dir_var.set(d)
            if self.on_change_callback:
                self.on_change_callback()
    
    def _on_type_change(self, value):
        """切换数据集时更新默认目录"""
        if value == "normal":
            self.benchmark_dir_var.set(DEFAULT_CHALLENGE_DIR)
        elif value == "question":
            self.benchmark_dir_var.set(DEFAULT_QUESTION_FILE)
        else:
            self.benchmark_dir_var.set(DEFAULT_BENCHMARK_DIR)
        if self.on_change_callback:
            self.on_change_callback()
    
    def get_benchmark_dir(self) -> str:
        """获取 benchmark 目录"""
        return self.benchmark_dir_var.get().strip()

    def get_dataset_type(self) -> str:
        """获取数据集类型：rare / normal / question"""
        return self.dataset_type_var.get().strip()
