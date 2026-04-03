"""基本参数配置 Section"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, List, Optional

from ...config.constants import (
    AGGREGATOR_MODELS,
    CHAIN_OPTIONS,
    TEST_OPTIONS,
    BACKEND_OPTIONS,
    DEFAULT_BACKEND,
    DEFAULT_TOKEN,
    DEFAULT_DIAGNOSIS_COUNT,
    DEFAULT_INTERACT_ROUND_NUM,
    DIAGNOSIS_COUNT_OPTIONS,
)
from .base_section import BaseSection


class ParamsSection(BaseSection):
    """基本参数配置区域"""
    
    def __init__(self, parent: tk.Frame, on_change_callback: Optional[Callable] = None, lang: str = "en"):
        super().__init__(parent, on_change_callback)
        self.lang = "zh" if lang == "zh" else "en"
        
        self.single_mode_widgets: List[tk.Widget] = []
        self.token_entries: List[tk.Entry] = []
        self.test_entries: List[tk.Entry] = []
        self.round_num_entries: List[tk.Entry] = []
        
        # 变量
        self.combo_mode_var = tk.BooleanVar(value=False)
        self.backend_var = tk.StringVar(value=DEFAULT_BACKEND)
        self.api_base_url_var = tk.StringVar(value="")
        self.api_key_var = tk.StringVar(value="")

        self.test_model_var = tk.StringVar(value=AGGREGATOR_MODELS[0] if AGGREGATOR_MODELS else "")
        self.token_var = tk.StringVar(value=str(DEFAULT_TOKEN))
        self.test_option_var = tk.IntVar(value=1)
        self.diagnosis_count_var = tk.IntVar(value=DEFAULT_DIAGNOSIS_COUNT)
        self.round_num_var = tk.IntVar(value=DEFAULT_INTERACT_ROUND_NUM)
        self.if_single_chain_var = tk.BooleanVar(value=False)
        self.use_reward_model_var = tk.BooleanVar(value=False)
        
        self.token_count_var = tk.IntVar(value=1)
        self.test_count_var = tk.IntVar(value=1)
        self.round_num_count_var = tk.IntVar(value=1)

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en
    
    def build(self):
        """构建 UI"""
        content = self.parent
        
        # 模式选择
        mode_frame = tk.Frame(content)
        mode_frame.pack(fill="x", pady=5)
        
        self.combo_mode_check = tk.Checkbutton(
            mode_frame,
            text=self._t("Enable combination mode (multi-parameter run)", "启用组合模式（多参数组合运行）"),
            variable=self.combo_mode_var,
            command=self._on_mode_change,
            font=("Arial", 10, "bold"),
            fg="blue"
        )
        self.combo_mode_check.pack(side="left")

        # Backend + API 配置（保持原风格的平铺行）
        backend_frame = tk.Frame(content)
        backend_frame.pack(fill="x", pady=5)
        
        tk.Label(backend_frame, text=self._t("Backend:", "Backend:"), font=("Arial", 9)).pack(side="left")
        self.backend_combo = ttk.Combobox(
            backend_frame,
            textvariable=self.backend_var,
            values=BACKEND_OPTIONS,
            width=15,
            state="readonly"
        )
        self.backend_combo.pack(side="left", padx=5)
        self.backend_combo.bind("<<ComboboxSelected>>", lambda e: self.notify_change())

        tk.Label(backend_frame, text=self._t("API Base URL:", "API Base URL:"), font=("Arial", 9)).pack(side="left", padx=(10, 2))
        self.api_base_url_entry = tk.Entry(
            backend_frame,
            textvariable=self.api_base_url_var,
            width=40
        )
        self.api_base_url_entry.pack(side="left", padx=2)
        self.api_base_url_entry.bind("<KeyRelease>", lambda e: self.notify_change())

        api_key_frame = tk.Frame(content)
        api_key_frame.pack(fill="x", pady=2)
        tk.Label(api_key_frame, text=self._t("API Key:", "API Key:"), font=("Arial", 9)).pack(side="left")
        self.api_key_entry = tk.Entry(
            api_key_frame,
            textvariable=self.api_key_var,
            width=70,
            show="*"
        )
        self.api_key_entry.pack(side="left", padx=5)
        self.api_key_entry.bind("<KeyRelease>", lambda e: self.notify_change())

        params_grid = tk.Frame(content)
        params_grid.pack(fill="x", pady=5)
        
        self._build_single_mode_frame(params_grid)
        self._build_multi_mode_frame(params_grid)
    
    def _build_single_mode_frame(self, parent: tk.Frame):
        """构建单选模式框架"""
        self.single_frame = tk.LabelFrame(parent, text=self._t("Single mode", "单选模式"), padx=10, pady=5)
        self.single_frame.pack(side="left", fill="both", expand=True, padx=5)
        
        # Aggregator
        tk.Label(self.single_frame, text="Aggregator:").grid(row=0, column=0, sticky="w", pady=3)
        self.test_model_combo = ttk.Combobox(
            self.single_frame,
            textvariable=self.test_model_var,
            values=AGGREGATOR_MODELS,
            width=22,
            state="readonly"
        )
        self.test_model_combo.grid(row=0, column=1, sticky="w", padx=5, pady=3)
        self.test_model_combo.bind("<<ComboboxSelected>>", lambda e: self.notify_change())
        self.single_mode_widgets.append(self.test_model_combo)
        
        # Token
        tk.Label(self.single_frame, text=self._t("Token:", "Token:")).grid(row=1, column=0, sticky="w", pady=3)
        self.token_entry = tk.Entry(
            self.single_frame,
            textvariable=self.token_var,
            width=24
        )
        self.token_entry.grid(row=1, column=1, sticky="w", padx=5, pady=3)
        self.token_entry.bind("<KeyRelease>", lambda e: self.notify_change())
        self.single_mode_widgets.append(self.token_entry)
        tk.Label(self.single_frame, text=self._t("(applies to all roles)", "(作用于所有角色)"), fg="gray", font=("Arial", 8)).grid(row=1, column=2, sticky="w")
        
        # Test
        tk.Label(self.single_frame, text="Test:").grid(row=2, column=0, sticky="w", pady=3)
        self.test_option_combo = ttk.Combobox(
            self.single_frame,
            textvariable=self.test_option_var,
            values=TEST_OPTIONS,
            width=22,
            state="readonly"
        )
        self.test_option_combo.grid(row=2, column=1, sticky="w", padx=5, pady=3)
        self.test_option_combo.bind("<<ComboboxSelected>>", lambda e: self.notify_change())
        self.single_mode_widgets.append(self.test_option_combo)

        # diagnosis_count（替代旧 round）
        tk.Label(self.single_frame, text=self._t("Diagnosis count:", "诊断个数:")).grid(row=3, column=0, sticky="w", pady=3)
        self.diagnosis_option_combo = ttk.Combobox(
            self.single_frame,
            textvariable=self.diagnosis_count_var,
            values=DIAGNOSIS_COUNT_OPTIONS,
            width=22,
            state="readonly"
        )
        self.diagnosis_option_combo.grid(row=3, column=1, sticky="w", padx=5, pady=3)
        self.diagnosis_option_combo.bind("<<ComboboxSelected>>", lambda e: self.notify_change())
        self.single_mode_widgets.append(self.diagnosis_option_combo)
        tk.Label(
            self.single_frame,
            text=self._t("(1=most likely diagnosis, 3=three possible diagnoses)", "(1=most likely diagnosis, 3=three possible diagnoses)"),
            fg="gray",
            font=("Arial", 8)
        ).grid(row=3, column=2, sticky="w")

        # round_num（interact 轮数）
        tk.Label(self.single_frame, text=self._t("round_num:", "round_num:")).grid(row=4, column=0, sticky="w", pady=3)
        self.round_num_entry = tk.Entry(
            self.single_frame,
            textvariable=self.round_num_var,
            width=24
        )
        self.round_num_entry.grid(row=4, column=1, sticky="w", padx=5, pady=3)
        self.round_num_entry.bind("<KeyRelease>", lambda e: self.notify_change())
        self.single_mode_widgets.append(self.round_num_entry)
        tk.Label(
            self.single_frame,
            text=self._t("(interact rounds, default 2)", "(interact轮数，默认2)"),
            fg="gray",
            font=("Arial", 8)
        ).grid(row=4, column=2, sticky="w")

        # Reward（移动到 round_num 下方）
        self.reward_model_check_single = tk.Checkbutton(
            self.single_frame,
            text=self._t("Enable Reward Model", "启用 Reward Model"),
            variable=self.use_reward_model_var,
            command=self.notify_change
        )
        self.reward_model_check_single.grid(row=5, column=0, columnspan=2, sticky="w", pady=3)
        self.single_mode_widgets.append(self.reward_model_check_single)
        
        # Chain
        self.chain_check = tk.Checkbutton(
            self.single_frame,
            text=self._t("Single-chain collaboration (chain)", "单链式协作 (chain)"),
            variable=self.if_single_chain_var,
            command=self.notify_change
        )
        self.chain_check.grid(row=6, column=0, columnspan=2, sticky="w", pady=3)
        self.single_mode_widgets.append(self.chain_check)

    def _build_multi_mode_frame(self, parent: tk.Frame):
        """构建组合模式框架"""
        self.multi_frame = tk.LabelFrame(parent, text=self._t("Combination mode (multi-select)", "组合模式（多选）"), padx=10, pady=5)
        
        # Aggregator 列表
        tk.Label(self.multi_frame, text="Aggregator:").grid(row=0, column=0, sticky="nw", pady=3)
        self.aggregator_listbox = tk.Listbox(
            self.multi_frame,
            selectmode=tk.MULTIPLE,
            height=6,
            width=20,
            exportselection=False
        )
        self.aggregator_listbox.grid(row=0, column=1, sticky="w", padx=5, pady=3)
        for m in AGGREGATOR_MODELS:
            self.aggregator_listbox.insert(tk.END, m)
        if AGGREGATOR_MODELS:
            self.aggregator_listbox.select_set(0)
        self.aggregator_listbox.bind("<<ListboxSelect>>", lambda e: self.notify_change())
        
        # Chain 列表
        tk.Label(self.multi_frame, text="Chain:").grid(row=1, column=0, sticky="nw", pady=3)
        self.chain_listbox = tk.Listbox(
            self.multi_frame,
            selectmode=tk.MULTIPLE,
            height=2,
            width=10,
            exportselection=False
        )
        self.chain_listbox.grid(row=1, column=1, sticky="w", padx=5, pady=3)
        for c in CHAIN_OPTIONS:
            self.chain_listbox.insert(tk.END, c)
        if "nochain" in CHAIN_OPTIONS:
            self.chain_listbox.select_set(CHAIN_OPTIONS.index("nochain"))
        self.chain_listbox.bind("<<ListboxSelect>>", lambda e: self.notify_change())
        
        # Token 配置
        self._build_token_config()
        
        # Test 配置
        self._build_test_config()

        # 诊断个数配置
        self._build_diagnosis_config()

        # round_num 配置
        self._build_round_num_config()
    
    def _build_token_config(self):
        """构建 Token 配置"""
        tk.Label(self.multi_frame, text=self._t("Token count:", "Token数量:")).grid(row=2, column=0, sticky="w", pady=3)
        token_count_frame = tk.Frame(self.multi_frame)
        token_count_frame.grid(row=2, column=1, sticky="w", padx=5, pady=3)
        
        self.token_count_combo = ttk.Combobox(
            token_count_frame,
            textvariable=self.token_count_var,
            values=list(range(1, 6)),
            width=5,
            state="readonly"
        )
        self.token_count_combo.pack(side="left")
        self.token_count_combo.bind("<<ComboboxSelected>>", lambda e: self._on_token_count_change())
        
        tk.Label(self.multi_frame, text=self._t("Token values:", "Token值:")).grid(row=3, column=0, sticky="nw", pady=3)
        self.token_entries_frame = tk.Frame(self.multi_frame)
        self.token_entries_frame.grid(row=3, column=1, sticky="w", padx=5, pady=3)
        self._create_token_entries(1)
    
    def _build_test_config(self):
        """构建 Test 配置"""
        tk.Label(self.multi_frame, text=self._t("Test count:", "Test数量:")).grid(row=4, column=0, sticky="w", pady=3)
        test_count_frame = tk.Frame(self.multi_frame)
        test_count_frame.grid(row=4, column=1, sticky="w", padx=5, pady=3)
        
        self.test_count_combo = ttk.Combobox(
            test_count_frame,
            textvariable=self.test_count_var,
            values=list(range(1, 11)),
            width=5,
            state="readonly"
        )
        self.test_count_combo.pack(side="left")
        self.test_count_combo.bind("<<ComboboxSelected>>", lambda e: self._on_test_count_change())
        tk.Label(
            test_count_frame,
            text=self._t("(auto-fill 1,2,3...)", "(选择后自动填充1,2,3...)"),
            fg="gray",
            font=("Arial", 8)
        ).pack(side="left", padx=5)
        
        tk.Label(self.multi_frame, text=self._t("Test ids:", "Test编号:")).grid(row=5, column=0, sticky="nw", pady=3)
        self.test_entries_frame = tk.Frame(self.multi_frame)
        self.test_entries_frame.grid(row=5, column=1, sticky="w", padx=5, pady=3)
        self._create_test_entries(1)

    def _build_diagnosis_config(self):
        tk.Label(self.multi_frame, text=self._t("Diagnosis count:", "诊断个数:")).grid(row=6, column=0, sticky="nw", pady=3)
        self.diagnosis_listbox = tk.Listbox(
            self.multi_frame,
            selectmode=tk.MULTIPLE,
            height=2,
            width=10,
            exportselection=False
        )
        self.diagnosis_listbox.grid(row=6, column=1, sticky="w", padx=5, pady=3)
        for v in DIAGNOSIS_COUNT_OPTIONS:
            self.diagnosis_listbox.insert(tk.END, str(v))
        self.diagnosis_listbox.select_set(0)
        self.diagnosis_listbox.bind("<<ListboxSelect>>", lambda e: self.notify_change())

    def _build_round_num_config(self):
        tk.Label(self.multi_frame, text=self._t("round_num count:", "round_num数量:")).grid(row=7, column=0, sticky="w", pady=3)
        round_count_frame = tk.Frame(self.multi_frame)
        round_count_frame.grid(row=7, column=1, sticky="w", padx=5, pady=3)

        self.round_num_count_combo = ttk.Combobox(
            round_count_frame,
            textvariable=self.round_num_count_var,
            values=list(range(1, 6)),
            width=5,
            state="readonly"
        )
        self.round_num_count_combo.pack(side="left")
        self.round_num_count_combo.bind("<<ComboboxSelected>>", lambda e: self._on_round_num_count_change())

        tk.Label(self.multi_frame, text=self._t("round_num values:", "round_num值:")).grid(row=8, column=0, sticky="nw", pady=3)
        self.round_num_entries_frame = tk.Frame(self.multi_frame)
        self.round_num_entries_frame.grid(row=8, column=1, sticky="w", padx=5, pady=3)
        self._create_round_num_entries(1)

        # Reward（组合模式同样移动到 round_num 下方）
        self.reward_model_check_multi = tk.Checkbutton(
            self.multi_frame,
            text=self._t("Enable Reward Model", "启用 Reward Model"),
            variable=self.use_reward_model_var,
            command=self.notify_change
        )
        self.reward_model_check_multi.grid(row=9, column=0, columnspan=2, sticky="w", pady=3)
    
    def _create_token_entries(self, count: int):
        """创建 Token 输入框"""
        for widget in self.token_entries_frame.winfo_children():
            widget.destroy()
        self.token_entries = []
        
        for i in range(count):
            frame = tk.Frame(self.token_entries_frame)
            frame.pack(fill="x", pady=1)
            
            tk.Label(frame, text=f"Token{i+1}:", width=6).pack(side="left")
            entry = tk.Entry(frame, width=12)
            entry.pack(side="left", padx=2)
            entry.insert(0, str(DEFAULT_TOKEN))
            entry.bind("<KeyRelease>", lambda e: self.notify_change())
            self.token_entries.append(entry)
    
    def _create_test_entries(self, count: int):
        """创建 Test 输入框"""
        for widget in self.test_entries_frame.winfo_children():
            widget.destroy()
        self.test_entries = []
        
        for i in range(count):
            frame = tk.Frame(self.test_entries_frame)
            frame.pack(fill="x", pady=1)
            
            tk.Label(frame, text=f"Test{i+1}:", width=6).pack(side="left")
            entry = tk.Entry(frame, width=8)
            entry.pack(side="left", padx=2)
            entry.insert(0, str(i + 1))
            entry.bind("<KeyRelease>", lambda e: self.notify_change())
            self.test_entries.append(entry)

    def _create_round_num_entries(self, count: int):
        for widget in self.round_num_entries_frame.winfo_children():
            widget.destroy()
        self.round_num_entries = []

        for i in range(count):
            frame = tk.Frame(self.round_num_entries_frame)
            frame.pack(fill="x", pady=1)

            tk.Label(frame, text=f"Round{i+1}:", width=7).pack(side="left")
            entry = tk.Entry(frame, width=8)
            entry.pack(side="left", padx=2)
            entry.insert(0, str(DEFAULT_INTERACT_ROUND_NUM))
            entry.bind("<KeyRelease>", lambda e: self.notify_change())
            self.round_num_entries.append(entry)
    
    def _on_token_count_change(self):
        count = self.token_count_var.get()
        self._create_token_entries(count)
        self.notify_change()
    
    def _on_test_count_change(self):
        count = self.test_count_var.get()
        self._create_test_entries(count)
        self.notify_change()
    
    def _on_round_num_count_change(self):
        count = self.round_num_count_var.get()
        self._create_round_num_entries(count)
        self.notify_change()
    
    def _on_mode_change(self):
        """模式切换处理"""
        if self.combo_mode_var.get():
            self.multi_frame.pack(side="left", fill="both", expand=True, padx=5)
            self.single_frame.config(text=self._t("Single mode (disabled)", "单选模式（已禁用）"))
            for w in self.single_mode_widgets:
                w.config(state="disabled")
        else:
            self.multi_frame.pack_forget()
            self.single_frame.config(text=self._t("Single mode", "单选模式"))
            for w in self.single_mode_widgets:
                if isinstance(w, ttk.Combobox):
                    w.config(state="readonly")
                else:
                    w.config(state="normal")
        self.notify_change()
    
    # ==================== Getters ====================
    def is_combo_mode(self) -> bool:
        return self.combo_mode_var.get()
    
    def get_token_values(self) -> List[int]:
        tokens = []
        for entry in self.token_entries:
            try:
                val = int(entry.get().strip())
                if val > 0:
                    tokens.append(val)
            except ValueError:
                pass
        return tokens if tokens else [DEFAULT_TOKEN]
    
    def get_test_values(self) -> List[int]:
        tests = []
        for entry in self.test_entries:
            try:
                val = int(entry.get().strip())
                if val > 0:
                    tests.append(val)
            except ValueError:
                pass
        return tests if tests else [1]

    def get_diagnosis_counts(self) -> List[int]:
        vals = []
        for i in self.diagnosis_listbox.curselection():
            try:
                vals.append(int(self.diagnosis_listbox.get(i)))
            except ValueError:
                pass
        return vals if vals else [DEFAULT_DIAGNOSIS_COUNT]

    def get_round_num_values(self) -> List[int]:
        vals = []
        for entry in self.round_num_entries:
            try:
                val = int(entry.get().strip())
                if val > 0:
                    vals.append(val)
            except ValueError:
                pass
        return vals if vals else [DEFAULT_INTERACT_ROUND_NUM]
    
    def get_selected_aggregators(self) -> List[str]:
        return [self.aggregator_listbox.get(i) for i in self.aggregator_listbox.curselection()] or [AGGREGATOR_MODELS[0]]
    
    def get_selected_chains(self) -> List[str]:
        return [self.chain_listbox.get(i) for i in self.chain_listbox.curselection()] or ["nochain"]
    
    def get_single_params(self) -> dict:
        """获取单选模式参数"""
        token_val = DEFAULT_TOKEN
        try:
            token_val = int(self.token_var.get().strip())
        except ValueError:
            pass

        round_num_val = DEFAULT_INTERACT_ROUND_NUM
        try:
            round_num_val = int(self.round_num_var.get())
        except ValueError:
            pass
        round_num_val = max(1, round_num_val)

        return {
            "model": self.test_model_var.get().strip(),
            "token": max(1, token_val),
            "test": self.test_option_var.get(),
            "diagnosis_count": int(self.diagnosis_count_var.get()),
            "round_num": round_num_val,
            "chain": "chain" if self.if_single_chain_var.get() else "nochain"
        }

    def get_backend(self) -> str:
        return self.backend_var.get().strip() or DEFAULT_BACKEND

    def get_api_key(self) -> str:
        return self.api_key_var.get().strip()

    def get_api_base_url(self) -> str:
        return self.api_base_url_var.get().strip()

    def is_reward_model_enabled(self) -> bool:
        return self.use_reward_model_var.get()
