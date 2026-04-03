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
        """构建日志区域"""
        log_frame = tk.Frame(parent)
        log_frame.pack(fill="both", expand=True, pady=5)
        
        self.log_text = tk.Text(log_frame, height=15, wrap="word")
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll = tk.Scrollbar(log_frame, command=self.log_text.yview)
        log_scroll.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=log_scroll.set)
        
        # 配置标签样式
        self.log_text.tag_configure("header", foreground="blue", font=("Arial", 10, "bold"))
        self.log_text.tag_configure("success", foreground="green")
        self.log_text.tag_configure("error", foreground="red")
        self.log_text.tag_configure("warning", foreground="orange")
        self.log_text.tag_configure("info", foreground="gray")
    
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
        """处理日志队列"""
        try:
            while not self.log_queue.empty():
                text, tag = self.log_queue.get_nowait()
                self.append_log(text, tag)
        except:
            pass
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete("1.0", tk.END)
    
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
