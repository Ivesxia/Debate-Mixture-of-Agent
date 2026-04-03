"""Section 基类"""

import tkinter as tk
from typing import Callable, Optional


class BaseSection:
    """所有 Section 的基类"""
    
    def __init__(self, parent: tk.Frame, on_change_callback: Optional[Callable] = None):
        self.parent = parent
        self.on_change_callback = on_change_callback
        self.widgets = {}
    
    def notify_change(self):
        """通知变更"""
        if self.on_change_callback:
            self.on_change_callback()
    
    def build(self):
        """构建 UI，子类需要实现"""
        raise NotImplementedError
