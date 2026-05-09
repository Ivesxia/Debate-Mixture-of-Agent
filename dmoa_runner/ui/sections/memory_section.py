"""记忆面板 Section：查看、读取、归纳历次运行记录"""

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, Dict, List, Optional

from ...config.constants import AGGREGATOR_MODELS
from ...core.memory_manager import MemoryManager
from .base_section import BaseSection


class MemorySection(BaseSection):
    """历史运行记忆面板"""

    def __init__(
        self,
        parent: tk.Frame,
        memory_manager: MemoryManager,
        lang: str = "en",
        get_api_config: Optional[Callable] = None,
    ):
        super().__init__(parent)
        self.lang = "zh" if lang == "zh" else "en"
        self.mm = memory_manager
        self._get_api_config = get_api_config  # () -> {api_key, backend, api_base_url}
        self._entries: List[dict] = []

        self.summarize_var  = tk.BooleanVar(value=False)
        self.sum_model_var  = tk.StringVar(value=AGGREGATOR_MODELS[0] if AGGREGATOR_MODELS else "gpt-4o")
        self.sum_maxtok_var = tk.IntVar(value=600)
        self.sum_temp_var   = tk.DoubleVar(value=0.5)
        self.use_cache_var  = tk.BooleanVar(value=True)

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en

    # ─────────────────────────────────────────────────────────────────
    def build(self):
        content = self.parent
        self._build_list_panel(content)
        self._build_summarize_config(content)
        self._build_content_area(content)
        self.refresh_list()

    # ── 列表面板 ──────────────────────────────────────────────────────
    def _build_list_panel(self, parent: tk.Frame):
        frame = tk.LabelFrame(parent, text=self._t("Past Runs", "历史运行记录"), padx=6, pady=4)
        frame.pack(fill="x", pady=(0, 4))

        # Listbox + scrollbar
        lb_frame = tk.Frame(frame)
        lb_frame.pack(fill="x", side="top")

        self.listbox = tk.Listbox(lb_frame, height=8, selectmode="single",
                                  font=("Consolas", 9), activestyle="dotbox")
        sb = tk.Scrollbar(lb_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")
        self.listbox.bind("<Double-Button-1>", lambda _e: self._on_read())

        # 横向滚动
        sb_x = tk.Scrollbar(frame, orient="horizontal", command=self.listbox.xview)
        self.listbox.configure(xscrollcommand=sb_x.set)
        sb_x.pack(fill="x")

        # 按钮行
        btn_row = tk.Frame(frame)
        btn_row.pack(fill="x", pady=(4, 0))

        tk.Button(btn_row, text=self._t("🔄 Refresh", "🔄 刷新"),
                  command=self.refresh_list, width=10).pack(side="left", padx=3)
        tk.Button(btn_row, text=self._t("📖 Read", "📖 读取记忆"),
                  command=self._on_read, width=12,
                  bg="#2196F3", fg="white", font=("Arial", 9, "bold")).pack(side="left", padx=3)
        tk.Button(btn_row, text=self._t("🗑 Delete", "🗑 删除条目"),
                  command=self._on_delete, width=10).pack(side="left", padx=3)
        tk.Button(btn_row, text=self._t("💣 Clear All", "💣 清空记忆"),
                  command=self._on_clear_all, width=10,
                  fg="red").pack(side="left", padx=3)

    # ── 归纳配置 ──────────────────────────────────────────────────────
    def _build_summarize_config(self, parent: tk.Frame):
        outer = tk.Frame(parent)
        outer.pack(fill="x", pady=(0, 4))

        # 复选框触发折叠
        self._sum_cfg_frame = tk.LabelFrame(
            outer, text=self._t("🤖 Summarize with Model", "🤖 使用模型归纳"), padx=6, pady=4
        )
        chk = tk.Checkbutton(
            outer,
            text=self._t("Enable summarization", "启用模型归纳"),
            variable=self.summarize_var,
            command=self._toggle_summarize,
            font=("Arial", 9, "bold"),
        )
        chk.pack(anchor="w")
        # 初始隐藏配置区
        self._toggle_summarize()

        cfg = self._sum_cfg_frame

        # Model + tokens + temp（API key / backend / base_url 来自「基本参数」）
        r1 = tk.Frame(cfg)
        r1.pack(fill="x", pady=2)
        tk.Label(r1, text=self._t("Model:", "归纳模型:"), width=10, anchor="w").pack(side="left")
        ttk.Combobox(r1, textvariable=self.sum_model_var,
                     values=AGGREGATOR_MODELS, width=26).pack(side="left", padx=4)
        tk.Label(r1, text=self._t("Max Tokens:", "最大Token:"),
                 width=11, anchor="w").pack(side="left", padx=(12, 0))
        tk.Spinbox(r1, textvariable=self.sum_maxtok_var, from_=100, to=4096,
                   increment=100, width=6).pack(side="left", padx=4)
        tk.Label(r1, text=self._t("Temp:", "温度:"), anchor="w").pack(side="left", padx=(8, 0))
        tk.Spinbox(r1, textvariable=self.sum_temp_var, from_=0.0, to=1.0,
                   increment=0.1, width=5, format="%.1f").pack(side="left", padx=4)
        tk.Checkbutton(r1, text=self._t("Use cache", "使用缓存"),
                       variable=self.use_cache_var).pack(side="left", padx=8)

        tk.Label(cfg,
                 text=self._t("(API key / backend / base URL are taken from Parameters section)",
                              "（API Key / 后端 / Base URL 来自「基本参数」配置）"),
                 fg="gray", font=("Arial", 8)).pack(anchor="w", pady=(2, 0))

    def _toggle_summarize(self):
        if self.summarize_var.get():
            self._sum_cfg_frame.pack(fill="x", pady=(2, 0))
        else:
            self._sum_cfg_frame.pack_forget()

    # ── 内容区 ────────────────────────────────────────────────────────
    def _build_content_area(self, parent: tk.Frame):
        lf = tk.LabelFrame(parent, text=self._t("Memory Content", "记忆内容"), padx=6, pady=4)
        lf.pack(fill="both", expand=True, pady=(0, 4))

        tf = tk.Frame(lf)
        tf.pack(fill="both", expand=True)

        self.content_text = tk.Text(tf, height=12, wrap="word",
                                    font=("Consolas", 9), bg="#f8f8f8")
        sb = tk.Scrollbar(tf, command=self.content_text.yview)
        self.content_text.configure(yscrollcommand=sb.set)
        self.content_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.content_text.tag_configure("header", foreground="#1565C0", font=("Arial", 10, "bold"))
        self.content_text.tag_configure("key", foreground="#6A1B9A", font=("Consolas", 9, "bold"))
        self.content_text.tag_configure("ok", foreground="green")
        self.content_text.tag_configure("err", foreground="red")
        self.content_text.tag_configure("summary_tag", foreground="#1B5E20",
                                        font=("Arial", 9, "italic"))

    # ── 动作 ──────────────────────────────────────────────────────────
    def refresh_list(self):
        self._entries = self.mm.load_all()
        self.listbox.delete(0, tk.END)
        for e in self._entries:
            self.listbox.insert(tk.END, e.get("label", e.get("timestamp", "?")))

    def _selected_entry(self) -> Optional[dict]:
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo(
                self._t("Info", "提示"),
                self._t("Please select an entry first.", "请先在列表中选择一条记忆。")
            )
            return None
        return self._entries[sel[0]]

    def _on_read(self):
        entry = self._selected_entry()
        if entry is None:
            return
        if self.summarize_var.get():
            self._read_with_summary(entry)
        else:
            self._display_raw(entry)

    def _display_raw(self, entry: dict):
        self.content_text.config(state="normal")
        self.content_text.delete("1.0", tk.END)

        stats = entry.get("stats", {})
        self._insert("=== " + entry.get("label", "") + " ===\n", "header")
        self._insert(f"\n时间: {entry.get('timestamp','')}\n", "key")
        self._insert(f"数据集: {entry.get('dataset','')}  ({entry.get('dataset_type','')})\n", "key")
        self._insert("\n参数组合:\n", "key")
        for c in entry.get("param_combos", []):
            self._insert(f"  · {c}\n")
        self._insert(
            f"\n统计:  ✅成功 {stats.get('success',0)}  "
            f"⏭跳过 {stats.get('skipped',0)}  "
            f"❌失败 {stats.get('failed',0)}  / 总 {stats.get('total',0)}\n",
        )
        self._insert("\n─── 运行日志 ───\n", "key")
        log = entry.get("log_content", "")
        self._insert(log if len(log) <= 6000 else log[:6000] + "\n…(日志已截断)")
        self.content_text.config(state="disabled")

    def _read_with_summary(self, entry: dict):
        # 先展示原始内容
        self._display_raw(entry)

        # 如果有缓存且用户允许使用缓存
        if self.use_cache_var.get() and entry.get("cached_summary"):
            self._append_summary(entry["cached_summary"], from_cache=True)
            return

        # 否则异步调用模型
        self._append_summary(self._t("⏳ Summarizing...", "⏳ 正在归纳，请稍候…"), from_cache=False)

        def _worker():
            try:
                cfg = self._get_api_config() if self._get_api_config else {}
                summary = MemoryManager.summarize(
                    entry=entry,
                    model=self.sum_model_var.get().strip(),
                    api_key=cfg.get("api_key", ""),
                    backend=cfg.get("backend", "openai"),
                    api_base_url=cfg.get("api_base_url") or None,
                    max_tokens=self.sum_maxtok_var.get(),
                    temperature=self.sum_temp_var.get(),
                )
                # 缓存
                self.mm.update_summary(entry["id"], summary)
                entry["cached_summary"] = summary
                self.parent.after(0, lambda: self._append_summary(summary, from_cache=False))
            except Exception as exc:
                self.parent.after(
                    0,
                    lambda: self._append_summary(
                        self._t(f"❌ Summarize failed: {exc}", f"❌ 归纳失败: {exc}"),
                        from_cache=False,
                    ),
                )

        threading.Thread(target=_worker, daemon=True).start()

    def _append_summary(self, text: str, from_cache: bool):
        self.content_text.config(state="normal")
        label = self._t(
            f"\n─── Model Summary {'(cached) ' if from_cache else ''}───\n",
            f"\n─── 模型归纳{'（缓存）' if from_cache else ''} ───\n",
        )
        self._insert(label, "key")
        self._insert(text + "\n", "summary_tag")
        self.content_text.see(tk.END)
        self.content_text.config(state="disabled")

    def _insert(self, text: str, tag: Optional[str] = None):
        if tag:
            self.content_text.insert(tk.END, text, tag)
        else:
            self.content_text.insert(tk.END, text)

    def _on_delete(self):
        entry = self._selected_entry()
        if entry is None:
            return
        if not messagebox.askyesno(
            self._t("Confirm", "确认"),
            self._t(f"Delete this entry?\n{entry.get('label','')}", f"确定删除这条记忆？\n{entry.get('label','')}"),
        ):
            return
        self.mm.delete_entry(entry["id"])
        self.refresh_list()
        self.content_text.config(state="normal")
        self.content_text.delete("1.0", tk.END)
        self.content_text.config(state="disabled")

    def _on_clear_all(self):
        if not messagebox.askyesno(
            self._t("Confirm", "确认"),
            self._t("Clear ALL memory entries?", "确定清空所有记忆条目？此操作不可撤销。"),
        ):
            return
        self.mm.clear_all()
        self.refresh_list()
        self.content_text.config(state="normal")
        self.content_text.delete("1.0", tk.END)
        self.content_text.config(state="disabled")
