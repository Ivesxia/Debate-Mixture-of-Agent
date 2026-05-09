"""运行控制与日志 Section"""

import tkinter as tk
from tkinter import ttk
from queue import Queue
from typing import Callable, Optional

from ...config.constants import DEFAULT_PARALLEL
from .base_section import BaseSection


class RunSection(BaseSection):
    """运行控制与日志区域"""
    
    def __init__(
        self,
        parent: tk.Frame,
        on_start: Optional[Callable] = None,
        on_stop: Optional[Callable] = None,
        lang: str = "en"
    ):
        super().__init__(parent)
        self.lang = "zh" if lang == "zh" else "en"
        self.on_start = on_start
        self.on_stop = on_stop

        self.parallel_var = tk.IntVar(value=DEFAULT_PARALLEL)
        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_label_var = tk.StringVar(value=self._t("Progress: 0/0", "进度: 0/0"))
        self.current_combo_var = tk.StringVar(value=self._t("None", "无"))
        self.current_output_var = tk.StringVar(value=self._t("None", "无"))
        self.parallel_status_var = tk.StringVar(value=self._t("None", "无"))

        self.log_queue = Queue()
        self.output_queue = Queue()
        self.human_review_var = tk.BooleanVar(value=False)

        self._agent_history: list = []        # [{"label": str, "content": str}]
        self._current_agent_label: str = ""   # label for what is currently in output_text

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en
    
    def build(self):
        """构建 UI"""
        content = self.parent
        
        self._build_control_buttons(content)
        self._build_progress_bar(content)
        self._build_status_panel(content)
        self._build_log_area(content)
    
    def _build_control_buttons(self, parent: tk.Frame):
        """构建控制按钮"""
        btn_frame = tk.Frame(parent)
        btn_frame.pack(fill="x", pady=5)
        
        tk.Button(
            btn_frame,
            text=self._t("▶ Start", "▶ 开始运行"),
            width=12,
            command=self._on_start_click,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=5)
        
        tk.Button(
            btn_frame,
            text=self._t("⏹ Stop", "⏹ 停止"),
            width=12,
            command=self._on_stop_click,
            bg="#f44336",
            fg="white",
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=5)

        # "Run Next" — 单条文件模式专用，默认隐藏
        self._run_next_btn = tk.Button(
            btn_frame,
            text=self._t("▶  Run Next", "▶  运行下一条"),
            bg="#FF6F00", fg="white",
            font=("Arial", 10, "bold"),
            padx=10,
        )
        # 不 pack — 由 main_window 根据模式控制显隐

        tk.Button(
            btn_frame,
            text=self._t("🗑 Clear Log", "🗑 清空日志"),
            width=12,
            command=self.clear_log
        ).pack(side="left", padx=5)

        # 并行数设置
        parallel_frame = tk.Frame(btn_frame)
        parallel_frame.pack(side="left", padx=20)
        tk.Label(parallel_frame, text=self._t("⚡ Parallel:", "⚡ 并行数:"), font=("Arial", 9, "bold")).pack(side="left")
        self.parallel_combo = ttk.Combobox(
            parallel_frame,
            textvariable=self.parallel_var,
            values=[1, 2, 3, 4, 5, 6, 8, 10, 12, 16],
            width=5,
            state="readonly"
        )
        self.parallel_combo.pack(side="left", padx=5)
        tk.Label(parallel_frame, text=self._t("(suggest 3-6)", "(建议3-6)"), fg="gray").pack(side="left")

        # 人工审阅开关
        review_frame = tk.Frame(btn_frame)
        review_frame.pack(side="left", padx=16)
        tk.Checkbutton(
            review_frame,
            text=self._t("👤 Human Review", "👤 人工中间审阅"),
            variable=self.human_review_var,
            font=("Arial", 9, "bold"),
            fg="#1565C0",
        ).pack(side="left")
        tk.Label(
            review_frame,
            text=self._t("(parallel=1 recommended)", "（建议parallel=1）"),
            fg="gray", font=("Arial", 8),
        ).pack(side="left")
    
    def show_run_next(self, command: Callable):
        """在控制行显示 Run Next 按钮（单条模式）。"""
        self._run_next_btn.config(command=command, state="disabled",
                                  text=self._t("▶  Run Next", "▶  运行下一条"))
        self._run_next_btn.pack(side="left", padx=5)

    def hide_run_next(self):
        """隐藏 Run Next 按钮（批量模式）。"""
        self._run_next_btn.pack_forget()

    def update_run_next(self, text: str, state: str):
        """更新 Run Next 按钮文字与状态。"""
        self._run_next_btn.config(text=text, state=state)

    def _build_progress_bar(self, parent: tk.Frame):
        """构建进度条"""
        progress_frame = tk.Frame(parent)
        progress_frame.pack(fill="x", pady=5)
        
        tk.Label(
            progress_frame,
            textvariable=self.progress_label_var,
            width=20
        ).pack(side="left")
        
        self.progress = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100
        )
        self.progress.pack(side="left", fill="x", expand=True, padx=10)
    
    def _build_status_panel(self, parent: tk.Frame):
        """构建状态面板"""
        task_frame = tk.LabelFrame(parent, text=self._t("📌 Current Status", "📌 当前运行状态"), padx=10, pady=5)
        task_frame.pack(fill="x", pady=5)
        
        # 当前组合
        combo_row = tk.Frame(task_frame)
        combo_row.pack(fill="x", pady=2)
        tk.Label(combo_row, text=self._t("Current combo:", "当前组合:"), font=("Arial", 9, "bold"), width=12, anchor="w").pack(side="left")
        tk.Label(
            combo_row,
            textvariable=self.current_combo_var,
            fg="blue",
            font=("Arial", 9)
        ).pack(side="left", fill="x", expand=True, anchor="w")
        
        # 输出文件
        file_row = tk.Frame(task_frame)
        file_row.pack(fill="x", pady=2)
        tk.Label(file_row, text=self._t("Output file:", "输出文件:"), font=("Arial", 9, "bold"), width=12, anchor="w").pack(side="left")
        tk.Label(
            file_row,
            textvariable=self.current_output_var,
            fg="green",
            font=("Arial", 9)
        ).pack(side="left", fill="x", expand=True, anchor="w")
        
        # 并行状态
        parallel_row = tk.Frame(task_frame)
        parallel_row.pack(fill="x", pady=2)
        tk.Label(parallel_row, text=self._t("Parallel state:", "并行状态:"), font=("Arial", 9, "bold"), width=12, anchor="w").pack(side="left")
        tk.Label(
            parallel_row,
            textvariable=self.parallel_status_var,
            fg="purple",
            font=("Arial", 9)
        ).pack(side="left", fill="x", expand=True, anchor="w")
    
    def _build_log_area(self, parent: tk.Frame):
        """构建日志与过程输出区域（Notebook 双标签）"""
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True, pady=5)

        # ── Tab 1: Log ──────────────────────────────────────────────────
        log_tab = tk.Frame(notebook)
        notebook.add(log_tab, text=self._t("📋 Log", "📋 日志"))

        log_frame = tk.Frame(log_tab)
        log_frame.pack(fill="both", expand=True)

        self.log_text = tk.Text(log_frame, height=15, wrap="word")
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll = tk.Scrollbar(log_frame, command=self.log_text.yview)
        log_scroll.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=log_scroll.set)

        self.log_text.tag_configure("header", foreground="blue", font=("Arial", 10, "bold"))
        self.log_text.tag_configure("success", foreground="green")
        self.log_text.tag_configure("error", foreground="red")
        self.log_text.tag_configure("warning", foreground="orange")
        self.log_text.tag_configure("info", foreground="gray")

        # ── Tab 2: Process Output ────────────────────────────────────────
        output_tab = tk.Frame(notebook)
        notebook.add(output_tab, text=self._t("📤 Process Output", "📤 过程输出"))

        # ── Agent header bar ─────────────────────────────────────────────
        self.agent_header_label = tk.Label(
            output_tab,
            text=self._t("🤖  —  no agent running", "🤖  —  暂无运行中的 Agent"),
            bg="#37474F", fg="#ECEFF1",
            font=("Consolas", 10, "bold"),
            anchor="w", padx=10, pady=6,
        )
        self.agent_header_label.pack(fill="x", side="top")

        # ── Controls row (buttons + history selector) ────────────────────
        btn_row = tk.Frame(output_tab)
        btn_row.pack(fill="x", side="top", pady=(2, 0))

        tk.Button(btn_row, text=self._t("🗑 Clear", "🗑 清空"),
                  command=self.clear_output).pack(side="left", padx=5, pady=2)
        tk.Button(btn_row, text=self._t("⬇ Bottom", "⬇ 底部"),
                  command=lambda: self.output_text.see(tk.END)).pack(side="left", padx=2, pady=2)

        tk.Label(btn_row, text="│", fg="#BDBDBD").pack(side="left", padx=6)
        tk.Label(btn_row, text=self._t("History:", "历史回看:"),
                 font=("Arial", 9, "bold")).pack(side="left", padx=(2, 2))

        self._history_combo = ttk.Combobox(btn_row, width=26, state="readonly")
        self._history_combo.pack(side="left", padx=2, pady=2)

        tk.Button(
            btn_row,
            text=self._t("👁 View", "👁 查看"),
            command=self._on_view_history,
            bg="#1565C0", fg="white",
            font=("Arial", 9, "bold"),
        ).pack(side="left", padx=4, pady=2)

        tk.Label(btn_row,
                 text=self._t("(auto-clears per agent)", "(每 Agent 自动清空)"),
                 fg="gray", font=("Arial", 8)).pack(side="left", padx=8)

        # ── History viewer panel (hidden by default, packs at bottom) ────
        self._history_frame = tk.Frame(output_tab, bd=1, relief="groove")

        hist_hdr = tk.Frame(self._history_frame, bg="#263238")
        hist_hdr.pack(fill="x")

        self._history_title_lbl = tk.Label(
            hist_hdr, text="", bg="#263238", fg="#B2EBF2",
            font=("Arial", 9, "bold"), anchor="w", padx=8,
        )
        self._history_title_lbl.pack(side="left", fill="x", expand=True, pady=3)

        tk.Button(
            hist_hdr, text=self._t("✖  Close", "✖  关闭"),
            command=self._hide_history_panel,
            bg="#263238", fg="#EF9A9A",
            relief="flat", font=("Arial", 9, "bold"),
        ).pack(side="right", padx=6, pady=2)

        hist_body = tk.Frame(self._history_frame)
        hist_body.pack(fill="both", expand=True)

        self._history_text = tk.Text(
            hist_body, height=7, wrap="word",
            bg="#2a2a2a", fg="#adbac7",
            font=("Consolas", 9), state="disabled",
        )
        self._history_text.pack(side="left", fill="both", expand=True)
        hist_scroll = tk.Scrollbar(hist_body, command=self._history_text.yview)
        hist_scroll.pack(side="right", fill="y")
        self._history_text.configure(yscrollcommand=hist_scroll.set)

        # ── Human-review inline panel (hidden by default, packs at bottom) ─
        self._notebook = notebook   # keep ref for tab switching
        self._output_tab = output_tab
        self._build_review_panel(output_tab)

        # ── Live output (fills middle between btn_row and bottom) ─────────
        out_frame = tk.Frame(output_tab)
        out_frame.pack(fill="both", expand=True, side="top")

        self.output_text = tk.Text(
            out_frame,
            height=12,
            wrap="word",
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="white",
            font=("Consolas", 9),
        )
        self.output_text.pack(side="left", fill="both", expand=True)
        out_scroll = tk.Scrollbar(out_frame, command=self.output_text.yview)
        out_scroll.pack(side="right", fill="y")
        self.output_text.configure(yscrollcommand=out_scroll.set)
    
    # ── Human-review inline panel ─────────────────────────────────────
    def _build_review_panel(self, parent: tk.Frame):
        self._review_on_done = None
        self._review_frame = tk.Frame(parent, bd=2, relief="ridge")
        # 不 pack — 由 show_review_panel 控制

        # 标题行
        hdr = tk.Frame(self._review_frame, bg="#E65100", padx=8, pady=5)
        hdr.pack(fill="x")
        self._review_hdr_lbl = tk.Label(
            hdr,
            text=self._t("👤  Human Review", "👤  人工审阅"),
            font=("Arial", 10, "bold"), bg="#E65100", fg="white", anchor="w",
        )
        self._review_hdr_lbl.pack(side="left", fill="x", expand=True)

        # 提示文字
        hint_row = tk.Frame(self._review_frame, padx=8, pady=4)
        hint_row.pack(fill="x")
        tk.Label(
            hint_row,
            text=self._t(
                "Feedback typed here will be injected into the remaining agents  "
                "(leave blank to skip):",
                "在此输入的反馈将注入到尚未运行的 Agent（留空则跳过）：",
            ),
            font=("Arial", 8), fg="#555", anchor="w",
        ).pack(anchor="w")

        # 反馈输入框
        input_frame = tk.Frame(self._review_frame, padx=8, pady=2)
        input_frame.pack(fill="x")
        self._review_input = tk.Text(
            input_frame, height=3, wrap="word",
            font=("Arial", 10), bg="#FFF8E1", insertbackground="#333",
        )
        self._review_input.pack(side="left", fill="x", expand=True)
        sb = tk.Scrollbar(input_frame, command=self._review_input.yview)
        self._review_input.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 按钮行
        btn_row = tk.Frame(self._review_frame, padx=8, pady=6)
        btn_row.pack(fill="x")
        tk.Button(
            btn_row,
            text=self._t("✅  Send Feedback", "✅  发送反馈"),
            command=self._review_send,
            bg="#2E7D32", fg="white",
            font=("Arial", 10, "bold"), padx=12, pady=4,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            btn_row,
            text=self._t("⏭  Skip", "⏭  跳过"),
            command=self._review_skip,
            font=("Arial", 10), padx=12, pady=4,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            btn_row,
            text=self._t("🛑  Abort Run", "🛑  中止运行"),
            command=self._review_abort,
            bg="#B71C1C", fg="white",
            font=("Arial", 10, "bold"), padx=12, pady=4,
        ).pack(side="left")

    def show_review_panel(self, agent_idx: int, total: int, on_done: Callable):
        """在 Process Output 底部显示审阅面板并切换到该标签。"""
        self._review_on_done = on_done
        self._review_hdr_lbl.config(
            text=self._t(
                f"👤  Human Review — Agent {agent_idx}/{total} completed",
                f"👤  人工审阅 — Agent {agent_idx}/{total} 已完成",
            )
        )
        self._review_input.delete("1.0", tk.END)
        self._review_frame.pack(fill="x", side="bottom")
        # 切换到 Process Output 标签（index=1）
        try:
            self._notebook.select(1)
        except Exception:
            pass
        self._output_tab.update_idletasks()   # 强制刷新布局
        self._review_input.focus_set()

    def hide_review_panel(self):
        self._review_frame.pack_forget()

    def _review_send(self):
        fb = self._review_input.get("1.0", tk.END).strip()
        self.hide_review_panel()
        if self._review_on_done:
            self._review_on_done(fb or None, False)

    def _review_skip(self):
        self.hide_review_panel()
        if self._review_on_done:
            self._review_on_done(None, False)

    def _review_abort(self):
        self.hide_review_panel()
        if self._review_on_done:
            self._review_on_done(None, True)

    def _on_start_click(self):
        if self.on_start:
            self.on_start()
    
    def _on_stop_click(self):
        if self.on_stop:
            self.on_stop()
    
    def append_log(self, text: str, tag: Optional[str] = None):
        """追加日志"""
        if tag:
            self.log_text.insert(tk.END, text + "\n", tag)
        else:
            self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
    
    def queue_log(self, text: str, tag: Optional[str] = None):
        """队列日志（线程安全）"""
        self.log_queue.put((text, tag))

    def process_log_queue(self):
        """处理日志队列与过程输出队列"""
        try:
            while not self.log_queue.empty():
                text, tag = self.log_queue.get_nowait()
                self.append_log(text, tag)
        except Exception:
            pass
        try:
            while not self.output_queue.empty():
                text = self.output_queue.get_nowait()
                self.append_output(text)
        except Exception:
            pass

    def clear_log(self):
        """清空日志"""
        self.log_text.delete("1.0", tk.END)

    def append_output(self, text: str):
        """追加过程输出"""
        self.output_text.insert(tk.END, text + "\n")
        self.output_text.see(tk.END)

    def queue_output(self, text: str):
        """队列过程输出（线程安全）"""
        self.output_queue.put(text)

    def clear_output(self):
        """清空过程输出（仅清空实时视图，历史保留）"""
        self.output_text.delete("1.0", tk.END)

    def show_agent_result(self, idx: int, total: int, agent_type: str, result: str):
        """在实时输出区展示 Agent 的实际回答（必须从主线程调用）。"""
        sep = "─" * 60
        header = f"\n{sep}\n🤖 Agent {idx}/{total}  ·  {agent_type}  —  Result\n{sep}\n"
        self.output_text.insert(tk.END, header)
        self.output_text.insert(tk.END, result.strip() + "\n")
        self.output_text.see(tk.END)

    # ── Agent header / history management ────────────────────────────────

    def start_agent(self, idx: int, total: int, agent_type: str, presenter: str = ""):
        """切换到新 Agent：保存当前输出到历史，清空实时区，更新顶部 header。
        必须在主线程调用（通过 master.after(0, ...) 从 worker 线程触发）。
        """
        # Save current live content to history before clearing
        current = self.output_text.get("1.0", tk.END).strip()
        if current:
            save_label = self._current_agent_label or self._t("🔧 Initialization", "🔧 初始化")
            self._agent_history.append({"label": save_label, "content": current})
            self._refresh_history_combo()

        # Build label for the agent now starting
        short_model = presenter.split("/")[-1][:22] if presenter else ""
        desc = f"{agent_type}  ·  {short_model}" if short_model else agent_type
        self._current_agent_label = f"Agent {idx}/{total}  ·  {desc}"

        self.agent_header_label.config(
            text=f"🤖  {self._current_agent_label}",
            bg="#1565C0", fg="#FFFFFF",
        )

        # Clear live view for the incoming agent
        self.output_text.delete("1.0", tk.END)

    def reset_agent_view(self):
        """新一轮运行开始时调用：清空历史和 header。"""
        self._agent_history.clear()
        self._current_agent_label = ""
        self._history_combo["values"] = []
        self._history_combo.set("")
        self._hide_history_panel()
        self.output_text.delete("1.0", tk.END)
        self.agent_header_label.config(
            text=self._t("🤖  —  no agent running", "🤖  —  暂无运行中的 Agent"),
            bg="#37474F", fg="#ECEFF1",
        )

    def _refresh_history_combo(self):
        labels = [h["label"] for h in self._agent_history]
        self._history_combo["values"] = labels
        if labels:
            self._history_combo.current(len(labels) - 1)

    def _on_view_history(self):
        sel = self._history_combo.get()
        if not sel:
            return
        for entry in self._agent_history:
            if entry["label"] == sel:
                self._history_title_lbl.config(text=f"  📜  {sel}")
                self._show_history_panel(entry["content"])
                return

    def _show_history_panel(self, content: str):
        self._history_frame.pack(fill="x", side="bottom")
        self._history_text.config(state="normal")
        self._history_text.delete("1.0", tk.END)
        self._history_text.insert("1.0", content)
        self._history_text.config(state="disabled")

    def _hide_history_panel(self):
        self._history_frame.pack_forget()

    def update_progress(self, progress: float, done: int, total: int):
        """更新进度"""
        self.progress_var.set(progress)
        if self.lang == "zh":
            self.progress_label_var.set(f"进度: {done}/{total} ({progress:.1f}%)")
        else:
            self.progress_label_var.set(f"Progress: {done}/{total} ({progress:.1f}%)")
    
    def update_status(self, combo: str, output: str, parallel_status: str):
        """更新状态"""
        self.current_combo_var.set(combo)
        self.current_output_var.set(output)
        self.parallel_status_var.set(parallel_status)
    
    def get_parallel_count(self) -> int:
        """获取并行数"""
        return self.parallel_var.get()

    def is_human_review_enabled(self) -> bool:
        """是否启用人工中间审阅"""
        return self.human_review_var.get()
