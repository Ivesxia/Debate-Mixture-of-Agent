"""工具函数"""

import os
from typing import Dict, Optional, Tuple
from tkinter import messagebox


def validate_params(params: Optional[Dict], config_key: str) -> bool:
    """验证配置参数"""
    if not params:
        messagebox.showerror("错误", f"配置 {config_key} 不存在！")
        return False
    
    n = len(params["agent_type_list"])
    if not (len(params["presenter_model_list"]) == n and len(params["debate_model_list"]) == n):
        messagebox.showerror("错误", f"配置 {config_key} 的 Agent 数量不一致！")
        return False
    
    for i, pm in enumerate(params["presenter_model_list"]):
        if not pm:
            messagebox.showerror("错误", f"配置 {config_key} 的 Agent {i + 1} Presenter 模型不能为空！")
            return False
    
    return True


def validate_directory(path: str, dataset_type: Optional[str] = None) -> Tuple[bool, str]:
    """验证目录/文件是否存在"""
    if not path:
        return False, "路径不能为空"
    if dataset_type == "question":
        if not os.path.isfile(path):
            return False, f"问题文件不存在: {path}"
        return True, ""
    if not os.path.isdir(path):
        return False, f"目录不存在: {path}"
    return True, ""


def format_time(seconds: float) -> str:
    """格式化时间"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.1f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
