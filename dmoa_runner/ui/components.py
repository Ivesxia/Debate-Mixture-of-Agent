"""可复用 UI 组件"""

import tkinter as tk


class CollapsibleFrame(tk.Frame):
    """可折叠的框架组件"""
    
    def __init__(self, parent, title: str = "", collapsed: bool = False, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.is_collapsed = collapsed
        
        # 头部
        self.header = tk.Frame(self, bg="#e0e0e0")
        self.header.pack(fill="x")
        
        # 切换按钮
        self.toggle_btn = tk.Label(
            self.header,
            text="▼ " if not collapsed else "▶ ",
            font=("Arial", 10),
            bg="#e0e0e0",
            cursor="hand2"
        )
        self.toggle_btn.pack(side="left", padx=5)
        
        # 标题
        self.title_label = tk.Label(
            self.header,
            text=title,
            font=("Arial", 10, "bold"),
            bg="#e0e0e0"
        )
        self.title_label.pack(side="left", pady=5)
        
        # 内容区域
        self.content = tk.Frame(self, padx=10, pady=5)
        if not collapsed:
            self.content.pack(fill="both", expand=True)
        
        # 绑定点击事件
        self.toggle_btn.bind("<Button-1>", self.toggle)
        self.title_label.bind("<Button-1>", self.toggle)
        self.header.bind("<Button-1>", self.toggle)
    
    def toggle(self, event=None):
        """切换折叠状态"""
        if self.is_collapsed:
            self.content.pack(fill="both", expand=True)
            self.toggle_btn.config(text="▼ ")
        else:
            self.content.pack_forget()
            self.toggle_btn.config(text="▶ ")
        self.is_collapsed = not self.is_collapsed

    def set_collapsed(self, collapsed: bool):
        """编程方式设置折叠状态（仅在需要变化时触发 toggle）。"""
        if self.is_collapsed != collapsed:
            self.toggle()


class ScrollableFrame(tk.Frame):
    """带滚动条的框架"""
    
    def __init__(self, parent, height: int = 350, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.canvas = tk.Canvas(self, height=height)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.inner_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")
        self.inner_frame.bind("<Configure>", self._on_frame_configure)
    
    def _on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def get_inner_frame(self):
        return self.inner_frame
