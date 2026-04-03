"""预览区 Section"""

import tkinter as tk
from typing import Callable, List, Optional

from .base_section import BaseSection


class PreviewSection(BaseSection):
    """输出文件名预览区域"""
    
    def __init__(self, parent: tk.Frame, on_refresh_callback: Optional[Callable] = None, lang: str = "en"):
        super().__init__(parent)
        self.lang = "zh" if lang == "zh" else "en"
        self.on_refresh_callback = on_refresh_callback
        
        self.combo_count_var = tk.StringVar(value=self._t("Combinations: 0", "组合数量: 0"))
        self.output_name_preview_var = tk.StringVar(value=self._t("(Configure Agent first)", "(请先配置 Agent)"))
        self.auto_generated_name = self._t("(Configure Agent first)", "(请先配置 Agent)")
        self.user_modified = False

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en
    
    def build(self):
        """构建 UI"""
        content = self.parent
        
        # 刷新按钮
        btn_frame = tk.Frame(content)
        btn_frame.pack(fill="x", pady=5)
        tk.Button(
            btn_frame,
            text=self._t("🔄 Refresh Preview", "🔄 刷新预览"),
            command=self._on_refresh,
            bg="#2196F3",
            fg="white"
        ).pack(side="left", padx=5)
        
        tk.Label(
            btn_frame,
            textvariable=self.combo_count_var,
            font=("Arial", 10, "bold"),
            fg="green"
        ).pack(side="left", padx=20)
        
        # 单选预览
        self.single_preview_frame = tk.Frame(content)
        self.single_preview_frame.pack(fill="x", pady=5)
        tk.Label(self.single_preview_frame, text=self._t("Output filename:", "输出文件名:")).pack(side="left")
        self.output_name_entry = tk.Entry(
            self.single_preview_frame,
            textvariable=self.output_name_preview_var,
            width=70,
            state="normal"
        )
        self.output_name_entry.pack(side="left", padx=10, fill="x", expand=True)
        
        # 绑定事件以检测用户修改
        self.output_name_entry.bind("<Key>", self._on_user_input)
        self.output_name_entry.bind("<FocusOut>", self._on_focus_out)
        
        # 组合预览
        self.multi_preview_frame = tk.Frame(content)
        self.combo_preview_text = tk.Text(
            self.multi_preview_frame,
            height=8,
            width=90,
            state="disabled"
        )
        self.combo_preview_text.pack(side="left", fill="both", expand=True)
        preview_scroll = tk.Scrollbar(self.multi_preview_frame, command=self.combo_preview_text.yview)
        preview_scroll.pack(side="right", fill="y")
        self.combo_preview_text.configure(yscrollcommand=preview_scroll.set)
    
    def _on_refresh(self):
        if self.on_refresh_callback:
            self.on_refresh_callback()
    
    def _on_user_input(self, event):
        self.user_modified = True
    
    def _on_focus_out(self, event):
        current = self.output_name_entry.get().strip()
        if current and current != "(请先配置 Agent)":
            self.user_modified = True
    
    def set_combo_mode(self, is_combo: bool):
        """设置组合模式"""
        if is_combo:
            self.single_preview_frame.pack_forget()
            self.multi_preview_frame.pack(fill="x", pady=5)
        else:
            self.multi_preview_frame.pack_forget()
            self.single_preview_frame.pack(fill="x", pady=5)
    
    def update_single_preview(self, filename: str, total: int = 1):
        """更新单选预览"""
        self.auto_generated_name = filename
        if not self.user_modified:
            self.output_name_preview_var.set(filename)
        self.combo_count_var.set(f"组合数量: {total}")
        if self.lang != "zh":
            self.combo_count_var.set(f"Combinations: {total}")
    
    def update_combo_preview(self, lines: List[str], total: int):
        """更新组合预览"""
        self.combo_count_var.set(f"组合数量: {total}")
        if self.lang != "zh":
            self.combo_count_var.set(f"Combinations: {total}")
        self.combo_preview_text.config(state="normal")
        self.combo_preview_text.delete("1.0", tk.END)
        self.combo_preview_text.insert(tk.END, "\n".join(lines))
        self.combo_preview_text.config(state="disabled")
    
    def get_custom_output_name(self) -> str:
        """获取自定义输出文件名"""
        if not hasattr(self, 'output_name_entry'):
            return ""
        custom_name = self.output_name_entry.get().strip()
        if not custom_name or custom_name in ("(请先配置 Agent)", "(Configure Agent first)"):
            return ""
        return custom_name if self.user_modified else ""
    
    def reset_output_name(self, filename: str):
        if not hasattr(self, 'output_name_entry'):
            return
        self.auto_generated_name = filename
        self.output_name_preview_var.set(filename)
        self.user_modified = False
