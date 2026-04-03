"""Agent 配置 Section"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict, List, Optional, Tuple
from itertools import product

from ...config.constants import (
    AGENT_TYPES,
    AVAILABLE_MODELS,
    DEBATER_MODELS,
    COMBINE_OPTIONS,
    STRUCTURE_ITEM_OPTIONS,
)
from ...config.presets import get_preset_config
from .base_section import BaseSection


class AgentSection(BaseSection):
    """Agent 配置区域"""
    
    def __init__(self, parent: tk.Frame, on_change_callback: Optional[Callable] = None, lang: str = "en"):
        super().__init__(parent, on_change_callback)
        self.lang = "zh" if lang == "zh" else "en"
        
        self.combine_agent_widgets: Dict = {}
        self.dataset_type = "rare"
        
        # 单选模式变量
        self.combine_var = tk.StringVar(value="combine1")
        self.structure_group_var = tk.StringVar(value=STRUCTURE_ITEM_OPTIONS[0])
        
        self.config_info_var = tk.StringVar(value="")
        self._is_combo_mode = False

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en
    
    def build(self):
        """构建 UI"""
        content = self.parent
        
        top_row = tk.Frame(content)
        top_row.pack(fill="x", pady=5)
        
        self._build_single_select_frame(top_row)
        self._build_multi_select_frame(top_row)
        
        tk.Label(
            top_row,
            textvariable=self.config_info_var,
            fg="blue",
            font=("Arial", 9, "bold")
        ).pack(side="right", padx=20)
        
        self._build_agent_config_area(content)
        self.refresh_all_configs()
    
    def _build_single_select_frame(self, parent: tk.Frame):
        """构建单选模式选择框架"""
        self.single_select_frame = tk.Frame(parent)
        self.single_select_frame.pack(side="left", fill="x", expand=True)
        
        # Combine
        combine_frame = tk.Frame(self.single_select_frame)
        combine_frame.pack(side="left", padx=10)
        tk.Label(combine_frame, text=self._t("Combine:", "Combine:"), font=("Arial", 9, "bold")).pack(side="left")
        self.combine_combo = ttk.Combobox(
            combine_frame,
            textvariable=self.combine_var,
            values=COMBINE_OPTIONS,
            width=12,
            state="readonly"
        )
        self.combine_combo.pack(side="left", padx=5)
        self.combine_combo.bind("<<ComboboxSelected>>", lambda e: self._on_config_change())

        # 结构组
        structure_group_frame = tk.Frame(self.single_select_frame)
        structure_group_frame.pack(side="left", padx=10)
        tk.Label(structure_group_frame, text=self._t("Structure:", "结构:"), font=("Arial", 9, "bold"), fg="darkgreen").pack(side="left")
        self.structure_group_combo = ttk.Combobox(
            structure_group_frame,
            textvariable=self.structure_group_var,
            values=STRUCTURE_ITEM_OPTIONS,
            width=12,
            state="readonly"
        )
        self.structure_group_combo.pack(side="left", padx=5)
        self.structure_group_combo.bind("<<ComboboxSelected>>", lambda e: self._on_config_change())
        tk.Label(structure_group_frame, text=self._t("(choose 5*2 ... 2*1)", "(可分别选择 5*2 ... 2*1)"), fg="gray", font=("Arial", 8)).pack(side="left")
    
    def _build_multi_select_frame(self, parent: tk.Frame):
        """构建组合模式选择框架"""
        self.multi_select_frame = tk.Frame(parent)
        
        # Combine Listbox
        combine_frame = tk.Frame(self.multi_select_frame)
        combine_frame.pack(side="left", padx=10)
        tk.Label(combine_frame, text=self._t("Combine:", "Combine:"), font=("Arial", 9, "bold")).pack(anchor="w")
        self.combine_listbox = tk.Listbox(
            combine_frame,
            selectmode=tk.MULTIPLE,
            height=7,
            width=12,
            exportselection=False
        )
        self.combine_listbox.pack()
        for opt in COMBINE_OPTIONS:
            self.combine_listbox.insert(tk.END, opt)
        self.combine_listbox.select_set(0)
        self.combine_listbox.bind("<<ListboxSelect>>", lambda e: self._on_config_change())

        # 结构（组合模式可多选）
        structure_frame = tk.Frame(self.multi_select_frame)
        structure_frame.pack(side="left", padx=10)
        tk.Label(structure_frame, text=self._t("Structure:", "结构:"), font=("Arial", 9, "bold"), fg="darkgreen").pack(anchor="w")
        self.structure_group_multi_listbox = tk.Listbox(
            structure_frame,
            selectmode=tk.MULTIPLE,
            height=8,
            width=10,
            exportselection=False
        )
        self.structure_group_multi_listbox.pack()
        for item in STRUCTURE_ITEM_OPTIONS:
            self.structure_group_multi_listbox.insert(tk.END, item)
        self.structure_group_multi_listbox.select_set(0)
        self.structure_group_multi_listbox.bind("<<ListboxSelect>>", lambda e: self._on_config_change())
    
    def _build_agent_config_area(self, parent: tk.Frame):
        """构建 Agent 配置区域"""
        self.agent_scroll_frame = tk.Frame(parent)
        self.agent_scroll_frame.pack(fill="both", expand=True, pady=5)
        
        self.agent_canvas = tk.Canvas(self.agent_scroll_frame, height=350)
        self.agent_scrollbar = tk.Scrollbar(
            self.agent_scroll_frame,
            orient="vertical",
            command=self.agent_canvas.yview
        )
        
        self.agent_canvas.pack(side="left", fill="both", expand=True)
        self.agent_scrollbar.pack(side="right", fill="y")
        self.agent_canvas.configure(yscrollcommand=self.agent_scrollbar.set)
        
        self.agent_inner_frame = tk.Frame(self.agent_canvas)
        self.agent_canvas.create_window((0, 0), window=self.agent_inner_frame, anchor="nw")
        self.agent_inner_frame.bind(
            "<Configure>",
            lambda e: self.agent_canvas.configure(scrollregion=self.agent_canvas.bbox("all"))
        )

    def _parse_structure_item(self, item: str) -> Optional[Tuple[int, int]]:
        try:
            agent_count_str, structure_str = item.split("*", 1)
            agent_count = int(agent_count_str.strip())
            structure = int(structure_str.strip())
            if structure not in (1, 2):
                return None
            if agent_count < 1:
                return None
            return structure, agent_count
        except Exception:
            return None
    
    def _on_config_change(self):
        """配置变化处理"""
        self.refresh_all_configs()
        self.notify_change()
    
    def set_combo_mode(self, is_combo: bool):
        """设置组合模式"""
        self._is_combo_mode = is_combo
        if is_combo:
            self.single_select_frame.pack_forget()
            self.multi_select_frame.pack(side="left", fill="x", expand=True)
        else:
            self.multi_select_frame.pack_forget()
            self.single_select_frame.pack(side="left", fill="x", expand=True)
        self.refresh_all_configs()

    def set_dataset_type(self, dataset_type: str):
        """外部切换数据集类型时调用；normal 时锁定为 All_info_agent"""
        if dataset_type not in ("rare", "normal", "question"):
            return
        self.dataset_type = dataset_type
        self.refresh_all_configs()
    
    def get_current_configs(self) -> List[Tuple[str, int, int]]:
        """获取当前配置组合列表"""
        if self._is_combo_mode:
            combines = [self.combine_listbox.get(i) for i in self.combine_listbox.curselection()] or ["combine1"]
            groups = [self.structure_group_multi_listbox.get(i) for i in self.structure_group_multi_listbox.curselection()] or [STRUCTURE_ITEM_OPTIONS[0]]
        else:
            combines = [self.combine_var.get()]
            groups = [self.structure_group_var.get()]

        result = []
        seen = set()
        for combine, group in product(combines, groups):
            parsed = self._parse_structure_item(group)
            if parsed is None:
                continue
            structure, agent_count = parsed
            key = (combine, structure, agent_count)
            if key in seen:
                continue
            seen.add(key)
            result.append(key)

        return result
    
    @staticmethod
    def get_config_key(combine: str, structure: int, agent_count: int) -> str:
        """生成配置键"""
        return f"{combine}_s{structure}_a{agent_count}"
    
    def refresh_all_configs(self):
        """刷新所有配置区域"""
        for w in self.agent_inner_frame.winfo_children():
            w.destroy()
        self.combine_agent_widgets = {}
        
        configs = self.get_current_configs()
        
        n_combines = len(set(c[0] for c in configs)) if configs else 0
        n_structures = len(set(c[1] for c in configs)) if configs else 0
        n_agents = len(set(c[2] for c in configs)) if configs else 0
        self.config_info_var.set(
            self._t(
                f"Configurations: {len(configs)} ({n_combines} Combine × {n_structures} Structure × {n_agents} Agents)",
                f"配置组合: {len(configs)} 个 ({n_combines} Combine × {n_structures} 结构 × {n_agents} Agent数)"
            )
        )
        
        for combine, structure, agent_count in configs:
            self._create_config_section(combine, structure, agent_count)
        
        self.agent_inner_frame.update_idletasks()
        self.agent_canvas.configure(scrollregion=self.agent_canvas.bbox("all"))
    
    def _create_config_section(self, combine: str, structure: int, agent_count: int):
        """创建单个配置区域"""
        config_key = self.get_config_key(combine, structure, agent_count)
        preset, has_preset = get_preset_config(combine, structure, agent_count)
        
        struct_desc = self._t("Presenter only", "仅Presenter") if structure == 1 else "Presenter+Debater"
        preset_indicator = self._t("🔒 Preset", "🔒 预设配置") if has_preset else self._t("✏️ Custom", "✏️ 自定义")
        title_color = "darkblue" if has_preset else "gray"
        
        title = f"📦 {combine} | 结构{structure}({struct_desc}) | {agent_count}个Agent | {preset_indicator}"
        
        config_frame = tk.LabelFrame(
            self.agent_inner_frame,
            text=title,
            padx=8,
            pady=5,
            font=("Arial", 9, "bold"),
            fg=title_color
        )
        config_frame.pack(fill="x", pady=5, padx=5)
        
        self.combine_agent_widgets[config_key] = {
            "type": [],
            "presenter": [],
            "debate": [],
            "combine": combine,
            "structure": structure,
            "agent_count": agent_count,
            "has_preset": has_preset,
            "is_locked": has_preset,
            "unlock_btn": None,
            "frame": config_frame
        }
        
        # 预设控制栏
        if has_preset:
            self._create_preset_control(config_frame, config_key)
        
        # 创建 Agent 行
        for i in range(agent_count):
            self._create_agent_row(config_frame, config_key, i, preset, structure)
        
        if has_preset:
            self._set_config_locked(config_key, True)
    
    def _create_preset_control(self, parent: tk.Frame, config_key: str):
        """创建预设控制栏"""
        control_row = tk.Frame(parent)
        control_row.pack(fill="x", pady=(0, 5))
        
        lock_status = tk.Label(
            control_row,
            text=self._t("📌 Preset locked", "📌 此配置已有预设，输入已锁定"),
            fg="blue",
            font=("Arial", 8)
        )
        lock_status.pack(side="left")
        
        unlock_btn = tk.Button(
            control_row,
            text=self._t("🔓 Unlock", "🔓 解锁编辑"),
            font=("Arial", 8),
            bg="#FF9800",
            fg="white",
            command=lambda k=config_key: self.toggle_config_lock(k)
        )
        unlock_btn.pack(side="right", padx=5)
        
        self.combine_agent_widgets[config_key]["unlock_btn"] = unlock_btn
        self.combine_agent_widgets[config_key]["lock_status"] = lock_status
    
    def _create_agent_row(self, parent: tk.Frame, config_key: str, index: int, preset: dict, structure: int):
        """创建单个 Agent 配置行"""
        row = tk.Frame(parent)
        row.pack(fill="x", pady=2)
        
        tk.Label(row, text=f"Agent{index+1}", width=6, font=("Arial", 8, "bold")).pack(side="left")
        
        # Type
        tk.Label(row, text=self._t("Type:", "类型:")).pack(side="left", padx=(5, 0))
        type_cb = ttk.Combobox(row, values=AGENT_TYPES, width=14)
        type_cb.pack(side="left", padx=2)
        preset_type = preset["agent_types"][index] if index < len(preset["agent_types"]) else AGENT_TYPES[0]
        forced_type = "All_info_agent" if self.dataset_type == "normal" else None
        type_cb.set(forced_type or preset_type)
        if forced_type:
            type_cb.config(state="disabled")
        else:
            type_cb.bind("<<ComboboxSelected>>", lambda e: self.notify_change())
        self.combine_agent_widgets[config_key]["type"].append(type_cb)
        
        # Presenter
        tk.Label(row, text="Presenter:").pack(side="left", padx=(10, 0))
        presenter_cb = ttk.Combobox(row, values=AVAILABLE_MODELS, width=30)
        presenter_cb.pack(side="left", padx=2)
        preset_presenter = preset["presenters"][index] if index < len(preset["presenters"]) else AVAILABLE_MODELS[0]
        presenter_cb.set(preset_presenter)
        presenter_cb.bind("<<ComboboxSelected>>", lambda e: self.notify_change())
        self.combine_agent_widgets[config_key]["presenter"].append(presenter_cb)
        
        # Debater (仅结构2)
        if structure == 2:
            tk.Label(row, text="Debater:").pack(side="left", padx=(10, 0))
            debate_cb = ttk.Combobox(row, values=DEBATER_MODELS, width=30)
            debate_cb.pack(side="left", padx=2)
            if preset["debaters"] and index < len(preset["debaters"]):
                preset_debater = preset["debaters"][index]
            else:
                preset_debater = AVAILABLE_MODELS[0]
            debate_cb.set(preset_debater)
            debate_cb.bind("<<ComboboxSelected>>", lambda e: self.notify_change())
            self.combine_agent_widgets[config_key]["debate"].append(debate_cb)
        else:
            self.combine_agent_widgets[config_key]["debate"].append(None)
    
    def toggle_config_lock(self, config_key: str):
        """切换配置锁定状态"""
        if config_key not in self.combine_agent_widgets:
            return
        
        widgets = self.combine_agent_widgets[config_key]
        is_locked = widgets["is_locked"]
        
        if is_locked:
            self._set_config_locked(config_key, False)
            widgets["is_locked"] = False
            widgets["unlock_btn"].config(text=self._t("🔒 Lock", "🔒 锁定"), bg="#4CAF50")
            widgets["lock_status"].config(text=self._t("✏️ Unlocked", "✏️ 已解锁，可自由编辑"), fg="green")
        else:
            preset, _ = get_preset_config(widgets["combine"], widgets["structure"], widgets["agent_count"])
            for i, cb in enumerate(widgets["type"]):
                if i < len(preset["agent_types"]):
                    cb.set(preset["agent_types"][i])
            for i, cb in enumerate(widgets["presenter"]):
                if i < len(preset["presenters"]):
                    cb.set(preset["presenters"][i])
            for i, cb in enumerate(widgets["debate"]):
                if cb is not None and preset["debaters"] and i < len(preset["debaters"]):
                    cb.set(preset["debaters"][i])
            
            self._set_config_locked(config_key, True)
            widgets["is_locked"] = True
            widgets["unlock_btn"].config(text=self._t("🔓 Unlock", "🔓 解锁编辑"), bg="#FF9800")
            widgets["lock_status"].config(text=self._t("📌 Preset locked", "📌 此配置已有预设，输入已锁定"), fg="blue")
        
        self.notify_change()
    
    def _set_config_locked(self, config_key: str, locked: bool):
        """设置配置锁定状态"""
        if config_key not in self.combine_agent_widgets:
            return
        
        widgets = self.combine_agent_widgets[config_key]
        state = "disabled" if locked else "readonly"
        
        for cb in widgets["type"]:
            if self.dataset_type == "normal":
                cb.config(state="disabled")
            else:
                cb.config(state=state)
        for cb in widgets["presenter"]:
            cb.config(state=state)
        for cb in widgets["debate"]:
            if cb is not None:
                cb.config(state=state)
    
    def collect_params_for_config(self, config_key: str) -> Optional[dict]:
        """收集指定配置的参数"""
        if config_key not in self.combine_agent_widgets:
            return None
        
        widgets = self.combine_agent_widgets[config_key]
        debate_list = []
        for cb in widgets["debate"]:
            if cb is None:
                debate_list.append(None)
            else:
                val = cb.get().strip()
                debate_list.append(None if val.lower() in ["", "none"] else val)

        if self.dataset_type == "normal":
            agent_type_list = ["All_info_agent"] * widgets["agent_count"]
        else:
            agent_type_list = [cb.get().strip() for cb in widgets["type"]]

        return {
            "agent_type_list": agent_type_list,
            "presenter_model_list": [cb.get().strip() for cb in widgets["presenter"]],
            "debate_model_list": debate_list,
            "combine": widgets["combine"],
            "structure": widgets["structure"],
            "agent_count": widgets["agent_count"]
        }
    
    def get_single_mode_widgets(self) -> List:
        """获取单选模式需要禁用的控件"""
        return [self.combine_combo, self.structure_group_combo]
