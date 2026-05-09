"""中间结果人工审阅对话框。

调用方式（必须在主线程中）：
    dialog = ReviewDialog(master, agent_idx, total_agents, result_text, context, on_done)
on_done(feedback: str | None, abort: bool) 在用户操作后被调用，然后对话框关闭。
abort=True 表示用户请求中止整个运行。
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional


class ReviewDialog:
    """显示单个 Agent 的中间输出，让用户输入反馈并传给后续 Agent。"""

    def __init__(
        self,
        master: tk.Tk,
        agent_idx: int,
        total_agents: int,
        result_text: str,
        context: str = "",          # 额外上下文（如当前任务文件夹）
        on_done: Optional[Callable[[Optional[str], bool], None]] = None,
        lang: str = "en",
    ):
        self._on_done = on_done
        self._lang = "zh" if lang == "zh" else "en"
        self._build(master, agent_idx, total_agents, result_text, context)

    def _t(self, en: str, zh: str) -> str:
        return zh if self._lang == "zh" else en

    def _build(self, master, agent_idx, total_agents, result_text, context):
        dlg = tk.Toplevel(master)
        dlg.title(
            self._t(
                f"🔍 Agent {agent_idx}/{total_agents} – Intermediate Review",
                f"🔍 Agent {agent_idx}/{total_agents} – 中间结果审阅",
            )
        )
        dlg.resizable(True, True)
        dlg.geometry("820x640")
        dlg.wm_attributes("-topmost", True)
        # 禁止关闭按钮绕过回调（视为跳过，不中止）
        dlg.protocol("WM_DELETE_WINDOW", self._on_skip)
        self._dlg = dlg

        # ── 标题栏 ────────────────────────────────────────────────────
        hdr = tk.Frame(dlg, bg="#1565C0", padx=12, pady=8)
        hdr.pack(fill="x")
        tk.Label(
            hdr,
            text=self._t(
                f"Agent {agent_idx} / {total_agents}  ·  Intermediate Result",
                f"Agent {agent_idx} / {total_agents}  ·  中间推理结果",
            ),
            bg="#1565C0", fg="white",
            font=("Arial", 12, "bold"),
        ).pack(side="left")
        if context:
            tk.Label(hdr, text=f"  [{context}]", bg="#1565C0", fg="#90CAF9",
                     font=("Arial", 9)).pack(side="left")

        progress_pct = int(agent_idx / total_agents * 100)
        pbar_frame = tk.Frame(hdr, bg="#1565C0")
        pbar_frame.pack(side="right")
        tk.Label(pbar_frame, text=self._t("Progress:", "进度:"),
                 bg="#1565C0", fg="white", font=("Arial", 9)).pack(side="left")
        pb = ttk.Progressbar(pbar_frame, maximum=100, value=progress_pct, length=120)
        pb.pack(side="left", padx=(4, 0))
        tk.Label(pbar_frame, text=f" {progress_pct}%", bg="#1565C0", fg="white",
                 font=("Arial", 9)).pack(side="left")

        body = tk.Frame(dlg, padx=10, pady=8)
        body.pack(fill="both", expand=True)

        # ── 中间结果展示 ──────────────────────────────────────────────
        res_lf = tk.LabelFrame(
            body,
            text=self._t("📄 Agent Output (read-only)", "📄 Agent 输出（只读）"),
            padx=6, pady=4,
        )
        res_lf.pack(fill="both", expand=True, pady=(0, 8))

        res_frame = tk.Frame(res_lf)
        res_frame.pack(fill="both", expand=True)
        res_text = tk.Text(
            res_frame, wrap="word", height=12,
            bg="#F5F5F5", font=("Consolas", 9), state="normal",
        )
        res_sb = tk.Scrollbar(res_frame, command=res_text.yview)
        res_text.configure(yscrollcommand=res_sb.set)
        res_text.pack(side="left", fill="both", expand=True)
        res_sb.pack(side="right", fill="y")
        res_text.insert(tk.END, result_text)
        res_text.config(state="disabled")

        # ── 反馈输入 ──────────────────────────────────────────────────
        fb_lf = tk.LabelFrame(
            body,
            text=self._t(
                "💡 Your suggestions for subsequent agents (optional)",
                "💡 您的改进建议（将传给后续 Agent，可留空跳过）",
            ),
            padx=6, pady=4,
        )
        fb_lf.pack(fill="both", expand=True, pady=(0, 8))

        fb_frame = tk.Frame(fb_lf)
        fb_frame.pack(fill="both", expand=True)
        self._fb_text = tk.Text(
            fb_frame, wrap="word", height=5,
            font=("Arial", 10), bg="#FFFDE7",
        )
        fb_sb = tk.Scrollbar(fb_frame, command=self._fb_text.yview)
        self._fb_text.configure(yscrollcommand=fb_sb.set)
        self._fb_text.pack(side="left", fill="both", expand=True)
        fb_sb.pack(side="right", fill="y")
        self._fb_text.focus_set()

        hint = self._t(
            "Tip: your feedback will be injected as [Expert Feedback] into the aggregator's context.",
            "提示：您的反馈将以 [Expert Feedback] 形式注入到 Aggregator 的上下文中。",
        )
        tk.Label(fb_lf, text=hint, fg="gray", font=("Arial", 8),
                 wraplength=780, justify="left").pack(anchor="w")

        # ── 按钮 ──────────────────────────────────────────────────────
        btn_row = tk.Frame(dlg, pady=8)
        btn_row.pack(fill="x", padx=10)

        tk.Button(
            btn_row,
            text=self._t("✅  Submit & Continue", "✅  提交建议并继续"),
            command=self._on_submit,
            bg="#4CAF50", fg="white",
            font=("Arial", 10, "bold"),
            padx=16, pady=6,
        ).pack(side="left", padx=6)

        tk.Button(
            btn_row,
            text=self._t("⏭  Skip  (no feedback)", "⏭  跳过（不输入建议）"),
            command=self._on_skip,
            bg="#9E9E9E", fg="white",
            font=("Arial", 10),
            padx=16, pady=6,
        ).pack(side="left", padx=6)

        # 分隔
        tk.Label(btn_row, text="   |   ", fg="#BDBDBD").pack(side="left")

        tk.Button(
            btn_row,
            text=self._t("🛑  Abort Run", "🛑  中止运行"),
            command=self._on_abort,
            bg="#B71C1C", fg="white",
            font=("Arial", 10, "bold"),
            padx=16, pady=6,
        ).pack(side="left", padx=6)

        # 绑定 Ctrl+Enter 快速提交
        dlg.bind("<Control-Return>", lambda _e: self._on_submit())

        tk.Label(
            btn_row,
            text=self._t("(Ctrl+Enter to submit)", "（Ctrl+Enter 快速提交）"),
            fg="gray", font=("Arial", 8),
        ).pack(side="left", padx=8)

        # 居中显示
        dlg.update_idletasks()
        w, h = dlg.winfo_width(), dlg.winfo_height()
        sw = master.winfo_screenwidth()
        sh = master.winfo_screenheight()
        dlg.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        dlg.grab_set()

    # ── 回调 ──────────────────────────────────────────────────────────
    def _on_submit(self):
        feedback = self._fb_text.get("1.0", tk.END).strip()
        self._dlg.grab_release()
        self._dlg.destroy()
        if self._on_done:
            self._on_done(feedback or None, False)

    def _on_skip(self):
        self._dlg.grab_release()
        self._dlg.destroy()
        if self._on_done:
            self._on_done(None, False)

    def _on_abort(self):
        self._dlg.grab_release()
        self._dlg.destroy()
        if self._on_done:
            self._on_done(None, True)
