"""主窗口模块"""

import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional


class _QueueWriter:
    """将 stdout/stderr 行写入队列，同时镜像到原始流。"""

    def __init__(self, queue, original):
        self._q = queue
        self._orig = original
        self._buf = ""
        self.encoding = getattr(original, "encoding", "utf-8")
        self.errors = getattr(original, "errors", "replace")

    def write(self, s):
        try:
            self._orig.write(s)
            self._orig.flush()
        except Exception:
            pass
        self._buf += s
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            self._q.put(line)
        return len(s)

    def flush(self):
        if self._buf:
            self._q.put(self._buf)
            self._buf = ""
        try:
            self._orig.flush()
        except Exception:
            pass

    def isatty(self):
        return False

    def readable(self):
        return False

    def writable(self):
        return True

import threading as _threading

from ..core.task_runner import TaskRunner, UserAbortError
from ..core.combination_generator import CombinationGenerator
from ..core.memory_manager import MemoryManager, build_entry_label
from ..utils.helpers import validate_params, validate_directory
from .review_dialog import ReviewDialog

from .components import CollapsibleFrame
from .sections import (
    ParamsSection,
    AgentSection,
    PreviewSection,
    DirSection,
    RunSection,
    MemorySection,
    KGSection,
    PatientInputSection,
)


class MoARunWindow:
    """MoA 运行主窗口"""
    
    def __init__(self, master: tk.Tk, lang: str = "en"):
        self.master = master
        self.lang = "zh" if lang == "zh" else "en"
        self.master.title(self._t("MoA Runner", "MoA 运行窗口"))
        self.master.geometry("1250x950")
        
        self.running_thread: Optional[threading.Thread] = None
        self.task_runner: Optional[TaskRunner] = None
        self.memory_manager = MemoryManager()

        # 运行时保存当前参数组合供 on_complete 使用
        self._current_param_combos: list = []
        self._current_benchmark_dir: str = ""
        self._current_mode: str = "batch"   # "batch" | "single"

        # single-case navigator state
        self._nav_cases: list = []   # [{"name": str, "data": dict|str}]
        self._nav_idx: int = 0

        self._create_main_scroll()
        self._build_ui()
        self._start_log_processor()

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en
    
    def _create_main_scroll(self):
        """创建主滚动区域"""
        self.main_container = tk.Frame(self.master)
        self.main_container.pack(fill="both", expand=True)
        
        self.main_canvas = tk.Canvas(self.main_container)
        self.main_scrollbar = tk.Scrollbar(
            self.main_container,
            orient="vertical",
            command=self.main_canvas.yview
        )
        
        self.main_canvas.pack(side="left", fill="both", expand=True)
        self.main_scrollbar.pack(side="right", fill="y")
        self.main_canvas.configure(yscrollcommand=self.main_scrollbar.set)
        
        self.scroll_frame = tk.Frame(self.main_canvas)
        self.canvas_window = self.main_canvas.create_window(
            (0, 0),
            window=self.scroll_frame,
            anchor="nw"
        )
        
        self.scroll_frame.bind("<Configure>", self._on_frame_configure)
        self.main_canvas.bind("<Configure>", self._on_canvas_configure)
        self.main_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
    
    def _on_frame_configure(self, event):
        self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        self.main_canvas.itemconfig(self.canvas_window, width=event.width - 20)
    
    def _on_mousewheel(self, event):
        self.main_canvas.yview_scroll(-int(event.delta / 120), "units")
    
    def _get_current_api_config(self) -> dict:
        """返回当前参数区的 API 配置，供子面板共用。"""
        return {
            "api_key":      self.params_section.get_api_key(),
            "backend":      self.params_section.get_backend(),
            "api_base_url": self.params_section.get_api_base_url(),
        }

    def _switch_mode(self, mode: str):
        """切换批量测试 / 单条测试模式。"""
        if mode == self._current_mode:
            return
        self._current_mode = mode

        if mode == "single":
            # 展开手动输入区 + 导航栏；DirSection 两种模式都可见
            self.patient_input_frame.set_collapsed(False)
            self.patient_input_section.enabled_var.set(True)
            self.patient_input_section._toggle_body()
            self._nav_frame.pack(fill="x", padx=10, pady=(0, 5),
                                 after=self.dir_section_frame)
            self._nav_reload_cases()
            self.run_section.show_run_next(self._nav_run_next)
            self._mode_batch_btn.config(bg="#B0BEC5", fg="#546E7A")
            self._mode_single_btn.config(bg="#1565C0", fg="white")
        else:
            # 折叠手动输入区，隐藏导航栏；DirSection 保持展开
            self.patient_input_frame.set_collapsed(True)
            self.patient_input_section.enabled_var.set(False)
            self.patient_input_section._toggle_body()
            self._nav_frame.pack_forget()
            self.run_section.hide_run_next()
            self._mode_batch_btn.config(bg="#1565C0", fg="white")
            self._mode_single_btn.config(bg="#B0BEC5", fg="#546E7A")

    def _build_ui(self):
        """构建 UI"""
        # ── 模式选择栏（最顶部）──────────────────────────────────────────
        mode_bar = tk.Frame(self.scroll_frame, bg="#ECEFF1", padx=14, pady=10)
        mode_bar.pack(fill="x", padx=10, pady=(8, 2))

        tk.Label(
            mode_bar,
            text=self._t("Mode:", "运行模式:"),
            font=("Arial", 11, "bold"), bg="#ECEFF1",
        ).pack(side="left", padx=(0, 12))

        self._mode_batch_btn = tk.Button(
            mode_bar,
            text=self._t("📁  Batch Testing", "📁  批量测试"),
            command=lambda: self._switch_mode("batch"),
            font=("Arial", 10, "bold"),
            bg="#1565C0", fg="white",
            padx=18, pady=7, relief="flat", cursor="hand2",
        )
        self._mode_batch_btn.pack(side="left", padx=(0, 3))

        self._mode_single_btn = tk.Button(
            mode_bar,
            text=self._t("✏️  Single Case", "✏️  单条测试"),
            command=lambda: self._switch_mode("single"),
            font=("Arial", 10, "bold"),
            bg="#B0BEC5", fg="#546E7A",
            padx=18, pady=7, relief="flat", cursor="hand2",
        )
        self._mode_single_btn.pack(side="left")

        tk.Label(
            mode_bar,
            text=self._t(
                "   Batch: reads patient files from directory   |   Single: manually enter one patient case",
                "   批量：读取目录中的病人文件   |   单条：手动输入单个病例",
            ),
            fg="#78909C", font=("Arial", 8), bg="#ECEFF1",
        ).pack(side="left", padx=12)

        # ── 病人信息手动输入区（单条模式，默认折叠）──────────────────────
        self.patient_input_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("✏️ Manual Patient Input", "✏️ 手动输入病人信息"),
            collapsed=True,
        )
        self.patient_input_frame.pack(fill="x", padx=10, pady=5)
        self.patient_input_section = PatientInputSection(
            self.patient_input_frame.content,
            lang=self.lang,
            get_api_config=self._get_current_api_config,
        )
        self.patient_input_section.build()

        # 目录选择区
        self.dir_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📁 Dataset", "📁 数据目录")
        )
        self.dir_section_frame.pack(fill="x", padx=10, pady=5)
        self.dir_section = DirSection(self.dir_section_frame.content, on_change_callback=self._on_dir_change, lang=self.lang)
        self.dir_section.build()

        # 单条模式病例导航栏（默认隐藏，切换到 single 模式时 pack）
        self._nav_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📂 Single-Case File Navigator", "📂 逐条运行导航"),
            collapsed=False,
        )
        self._build_case_nav(self._nav_frame.content)

        # 参数配置区
        self.params_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📋 Parameters", "📋 基本参数配置")
        )
        self.params_section_frame.pack(fill="x", padx=10, pady=5)
        self.params_section = ParamsSection(
            self.params_section_frame.content,
            on_change_callback=self._on_params_change,
            lang=self.lang,
        )
        self.params_section.build()
        
        # Agent 配置区
        self.agent_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("🤖 Combine × Structure", "🤖 Combine × 结构 配置")
        )
        self.agent_section_frame.pack(fill="x", padx=10, pady=5)
        self.agent_section = AgentSection(
            self.agent_section_frame.content,
            on_change_callback=self._on_config_change,
            lang=self.lang,
        )
        self.agent_section.build()
        
        # 预览区
        self.preview_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📄 Output Preview", "📄 输出文件名预览")
        )
        self.preview_section_frame.pack(fill="x", padx=10, pady=5)
        self.preview_section = PreviewSection(
            self.preview_section_frame.content,
            on_refresh_callback=self.update_preview,
            lang=self.lang,
        )
        self.preview_section.build()
        
        # KG 注入区
        self.kg_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📚 Knowledge Graph (KG)", "📚 知识图谱（KG）注入")
        )
        self.kg_section_frame.pack(fill="x", padx=10, pady=5)
        self.kg_section = KGSection(self.kg_section_frame.content, lang=self.lang)
        self.kg_section.build()

        # 运行控制区
        self.run_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("▶️ Run & Logs", "▶️ 运行控制与日志")
        )
        self.run_section_frame.pack(fill="x", padx=10, pady=5)
        self.run_section = RunSection(
            self.run_section_frame.content,
            on_start=self.start_run,
            on_stop=self.stop_run,
            lang=self.lang,
        )
        self.run_section.build()

        # 记忆面板
        self.memory_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📝 Run Memory", "📝 运行记忆")
        )
        self.memory_section_frame.pack(fill="x", padx=10, pady=5)
        self.memory_section = MemorySection(
            self.memory_section_frame.content,
            memory_manager=self.memory_manager,
            lang=self.lang,
            get_api_config=self._get_current_api_config,
        )
        self.memory_section.build()

        # 初始化预览
        self.update_preview()
    
    def _start_log_processor(self):
        """启动日志处理器"""
        def process():
            self.run_section.process_log_queue()
            self.master.after(100, process)
        self.master.after(100, process)

    def _on_dir_change(self):
        """dataset 切换时联动 agent 配置禁用/启用"""
        dataset_type = self.dir_section.get_dataset_type()
        self.agent_section.set_dataset_type(dataset_type)
        self.update_preview()
        if self._current_mode == "single":
            self._nav_reload_cases()
    
    def _on_params_change(self):
        """参数变化回调"""
        is_combo = self.params_section.is_combo_mode()
        self.agent_section.set_combo_mode(is_combo)
        self.preview_section.set_combo_mode(is_combo)
        
        # 更新单选模式控件状态
        single_widgets = self.agent_section.get_single_mode_widgets()
        if is_combo:
            for w in single_widgets:
                w.config(state="disabled")
        else:
            for w in single_widgets:
                if isinstance(w, ttk.Combobox):
                    w.config(state="readonly")
                else:
                    w.config(state="normal")
        
        self.update_preview()
    
    def _on_config_change(self):
        """配置变化回调"""
        self.update_preview()
    
    def _get_single_case_prefix(self) -> str:
        """单条模式输出文件名前缀（病例名或 manual）。"""
        if self._nav_cases:
            return self._nav_cases[self._nav_idx]["name"]
        return "manual"

    def update_preview(self):
        """更新预览"""
        use_reward_model = self.params_section.is_reward_model_enabled()
        if self.params_section.is_combo_mode():
            combinations = self._generate_combinations()
            dataset_type = self.dir_section.get_dataset_type()
            lines, total = CombinationGenerator.generate_preview_lines(
                combinations,
                dataset_type=dataset_type,
                use_reward_model=use_reward_model,
            )
            if self._current_mode == "single":
                prefix = self._get_single_case_prefix()
                lines = [f"{prefix}_{ln}" for ln in lines]
            self.preview_section.update_combo_preview(lines, total)
        else:
            try:
                params = self.params_section.get_single_params()
                model = params["model"]

                if not model:
                    self.preview_section.update_single_preview(self._t("(Please select Aggregator model)", "(请选择 Aggregator 模型)"))
                    return

                combos = self._generate_single_mode_combinations()
                if not combos:
                    self.preview_section.update_single_preview(self._t("(Configure Agent first)", "(请先配置 Agent)"))
                    return

                first = combos[0]
                dataset_type = self.dir_section.get_dataset_type()
                filename = CombinationGenerator.generate_output_name(
                    first[0], first[1], first[2], first[3], first[4], first[5], first[6], first[7], first[8],
                    dataset_type=dataset_type,
                    use_reward_model=use_reward_model,
                )
                if self._current_mode == "single":
                    filename = f"{self._get_single_case_prefix()}_{filename}"
                if len(combos) > 1:
                    filename = f"{filename} (+{len(combos)-1} more)"
                self.preview_section.update_single_preview(filename, total=len(combos))
            except Exception as e:
                self.preview_section.update_single_preview(self._t(f"(Preview error: {str(e)[:30]})", f"(预览错误: {str(e)[:30]})"))
    
    def _generate_combinations(self):
        """生成所有组合"""
        models = self.params_section.get_selected_aggregators()
        tokens = self.params_section.get_token_values()
        configs = self.agent_section.get_current_configs()
        tests = self.params_section.get_test_values()
        chains = self.params_section.get_selected_chains()
        diagnosis_counts = self.params_section.get_diagnosis_counts()
        round_nums = self.params_section.get_round_num_values()
        
        return CombinationGenerator.generate_combinations(
            models=models,
            tokens=tokens,
            configs=configs,
            tests=tests,
            chains=chains,
            diagnosis_counts=diagnosis_counts,
            round_nums=round_nums,
        )

    def _generate_single_mode_combinations(self):
        """单选模式也按当前结构组展开组合"""
        params = self.params_section.get_single_params()
        model = params["model"]
        if not model:
            return []
        configs = self.agent_section.get_current_configs()
        combinations = []
        for combine, structure, agent_count in configs:
            combinations.append((
                model,
                params["token"],
                combine,
                structure,
                agent_count,
                params["test"],
                params["chain"],
                params["diagnosis_count"],
                params["round_num"],
            ))
        return combinations
    
    def _make_review_callback(self):
        """
        返回一个可被 worker 线程调用的回调。
        调用时阻塞 worker，在主线程于 Process Output 底部显示内嵌审阅面板，
        用户操作后解除阻塞并返回反馈文本（或 None）。
        若用户点击「中止运行」，抛出 UserAbortError 立即终止当前 MoA。
        串行锁保证多个并行任务不会同时触发多个审阅面板。
        """
        lock = _threading.Lock()

        def callback(agent_idx: int, total_agents: int, result_text: str) -> Optional[str]:
            with lock:
                event = _threading.Event()
                result_holder: list = [None, False]

                def _on_done(fb: Optional[str], abort: bool):
                    result_holder[0] = fb
                    result_holder[1] = abort
                    event.set()

                self.master.after(
                    0,
                    lambda: self.run_section.show_review_panel(agent_idx, total_agents, _on_done),
                )
                event.wait()    # 阻塞 worker 线程直到用户操作
                fb, abort = result_holder[0], result_holder[1]

            if abort:
                self.run_section.queue_log(
                    self._t(
                        f"  🛑 [Agent {agent_idx}/{total_agents}] Run aborted by user.",
                        f"  🛑 [Agent {agent_idx}/{total_agents}] 用户请求中止运行。",
                    ),
                    "warning",
                )
                raise UserAbortError("User aborted from review panel")

            if fb:
                self.run_section.queue_log(
                    self._t(
                        f"  💡 [Agent {agent_idx}/{total_agents}] User feedback injected.",
                        f"  💡 [Agent {agent_idx}/{total_agents}] 用户建议已注入。",
                    ),
                    "info",
                )
            else:
                self.run_section.queue_log(
                    self._t(
                        f"  ⏭ [Agent {agent_idx}/{total_agents}] Skipped (no feedback).",
                        f"  ⏭ [Agent {agent_idx}/{total_agents}] 已跳过（无建议）。",
                    ),
                    "info",
                )
            return fb

        return callback

    # ── 单条模式病例导航栏 ────────────────────────────────────────────
    def _build_case_nav(self, frame: tk.Frame):
        """在 CollapsibleFrame.content 内构建病例导航内容（单条模式专用）。"""
        # 状态行
        self._nav_status_lbl = tk.Label(
            frame,
            text=self._t("Select a directory in 📁 Dataset above to load cases.",
                         "请先在上方「📁 数据目录」中选择目录以加载病例。"),
            fg="#546E7A", font=("Arial", 8),
        )
        self._nav_status_lbl.pack(anchor="w", pady=(0, 6))

        # 导航行
        nav_row = tk.Frame(frame)
        nav_row.pack(fill="x")

        self._nav_prev_btn = tk.Button(
            nav_row, text="◀  Prev", command=self._nav_prev,
            width=8, state="disabled",
        )
        self._nav_prev_btn.pack(side="left", padx=(0, 4))

        self._nav_counter_lbl = tk.Label(
            nav_row, text="—  /  —",
            font=("Arial", 10, "bold"), fg="#1565C0", width=10,
        )
        self._nav_counter_lbl.pack(side="left")

        self._nav_next_btn = tk.Button(
            nav_row, text="Next  ▶", command=self._nav_next,
            width=8, state="disabled",
        )
        self._nav_next_btn.pack(side="left", padx=4)

        self._nav_name_lbl = tk.Label(
            nav_row, text="", fg="#424242", font=("Arial", 9, "italic"),
        )
        self._nav_name_lbl.pack(side="left", padx=12)


    def _nav_reload_cases(self):
        """从 DirSection 当前目录重新加载病例列表。"""
        import os, json as _json
        directory = self.dir_section.get_benchmark_dir().strip()
        self._nav_cases = []
        self._nav_idx = 0
        if not directory or not os.path.isdir(directory):
            self._nav_status_lbl.config(
                text=self._t("No valid directory selected in Dataset panel.",
                             "请先在「数据目录」中选择有效目录。"),
                fg="#546E7A",
            )
            self._nav_counter_lbl.config(text="—  /  —")
            self._nav_name_lbl.config(text="")
            self._nav_prev_btn.config(state="disabled")
            self._nav_next_btn.config(state="disabled")
            self.run_section.update_run_next(self._t("▶  Run Next", "▶  运行下一条"), "disabled")
            return

        cases = []
        try:
            for name in sorted(os.listdir(directory)):
                folder = os.path.join(directory, name)
                info_file = os.path.join(folder, "patient_info.json")
                if not (os.path.isdir(folder) and os.path.exists(info_file)):
                    continue
                with open(info_file, encoding="utf-8") as f:
                    raw = _json.load(f)
                data = raw.get("Follow-up Presentation", raw)
                if isinstance(data, str):
                    try:
                        data = _json.loads(data)
                    except Exception:
                        pass
                cases.append({"name": name, "data": data})
        except Exception as exc:
            self._nav_status_lbl.config(
                text=self._t(f"❌ Load failed: {exc}", f"❌ 加载失败: {exc}"), fg="red")
            return

        self._nav_cases = cases
        n = len(cases)
        if n == 0:
            self._nav_status_lbl.config(
                text=self._t("⚠ No patient_info.json files found in sub-directories.",
                             "⚠ 未找到含 patient_info.json 的子目录。"),
                fg="orange",
            )
            return

        self._nav_status_lbl.config(
            text=self._t(f"✅  {n} cases loaded  ·  {os.path.basename(directory)}",
                         f"✅  已加载 {n} 条病例  ·  {os.path.basename(directory)}"),
            fg="#2E7D32",
        )
        self.run_section.update_run_next(self._t("▶  Run Next", "▶  运行下一条"), "disabled")
        self._nav_load_case(0)

    def _nav_load_case(self, idx: int):
        self._nav_idx = idx
        total = len(self._nav_cases)
        case = self._nav_cases[idx]
        self._nav_counter_lbl.config(text=f"{idx + 1}  /  {total}")
        self._nav_name_lbl.config(text=case["name"])
        self._nav_prev_btn.config(state="normal" if idx > 0 else "disabled")
        self._nav_next_btn.config(state="normal" if idx < total - 1 else "disabled")
        self.run_section.update_run_next(self._t("▶  Run Next", "▶  运行下一条"), "disabled")
        self.update_preview()

    def _nav_prev(self):
        if self._nav_idx > 0:
            self._nav_load_case(self._nav_idx - 1)

    def _nav_next(self):
        if self._nav_idx < len(self._nav_cases) - 1:
            self._nav_load_case(self._nav_idx + 1)

    def _nav_run_next(self):
        next_idx = self._nav_idx + 1
        self._nav_load_case(next_idx)
        self.run_section.update_run_next(
            self._t(f"Running {next_idx + 1}…", f"正在运行第 {next_idx + 1} 条…"), "disabled"
        )
        self.start_run()

    def _nav_on_run_complete(self):
        """主线程回调：当前病例运行结束，激活 Run Next（如有）。"""
        total = len(self._nav_cases)
        current = self._nav_idx
        if current < total - 1:
            nxt = current + 2
            self.run_section.update_run_next(
                self._t(f"▶  Run Next  ({nxt}/{total})", f"▶  运行下一条  ({nxt}/{total})"),
                "normal",
            )
        else:
            self.run_section.update_run_next(
                self._t("✅ All cases complete", "✅ 全部完成"), "disabled"
            )

    def start_run(self):
        """开始运行"""
        if self.running_thread and self.running_thread.is_alive():
            messagebox.showinfo(self._t("Info", "提示"), self._t("A run is already in progress", "运行已在进行中"))
            return
        
        # 验证目录/文件（单条模式跳过目录检查）
        benchmark_dir = self.dir_section.get_benchmark_dir()
        dataset_type = self.dir_section.get_dataset_type()
        if self._current_mode != "single":
            valid, msg = validate_directory(benchmark_dir, dataset_type=dataset_type)
            if not valid:
                messagebox.showerror(self._t("Error", "错误"), f"benchmark_dir {msg}")
                return
        
        # 收集所有配置参数
        configs = self.agent_section.get_current_configs()
        all_config_params = {}
        
        for combine, structure, agent_count in configs:
            config_key = self.agent_section.get_config_key(combine, structure, agent_count)
            params = self.agent_section.collect_params_for_config(config_key)
            if not validate_params(params, config_key):
                return
            all_config_params[config_key] = params
        
        # 生成参数组合
        if self.params_section.is_combo_mode():
            param_combinations = self._generate_combinations()
            self.run_section.append_log(
                self._t(
                    f"=== Combination mode: {len(param_combinations)} combinations ===",
                    f"=== 组合模式：共 {len(param_combinations)} 种组合 ===",
                ),
                "header"
            )
        else:
            param_combinations = self._generate_single_mode_combinations()
            self.run_section.append_log(
                self._t(
                    f"=== Single mode: {len(param_combinations)} combinations ===",
                    f"=== 单选模式：共 {len(param_combinations)} 种组合 ===",
                ),
                "header"
            )

        if not param_combinations:
            messagebox.showerror(self._t("Error", "错误"), self._t("No runnable combinations generated", "未生成可运行组合"))
            return
        
        # 创建任务执行器
        backend = self.params_section.get_backend()
        api_key = self.params_section.get_api_key()
        api_base_url = self.params_section.get_api_base_url()
        use_reward_model = self.params_section.is_reward_model_enabled()

        kg_text = self.kg_section.get_kg_text() if self.kg_section.is_enabled() else ""
        kg_targets = self.kg_section.get_targets() if self.kg_section.is_enabled() else set()
        if kg_text:
            self.run_section.append_log(
                self._t(
                    f"📚 KG enabled ({len(kg_text)} chars) → targets: {', '.join(kg_targets) or 'none'}",
                    f"📚 KG 注入已启用（{len(kg_text)} 字符）→ 目标: {', '.join(kg_targets) or '无'}",
                ),
                "info",
            )

        human_review = self.run_section.is_human_review_enabled()
        if human_review:
            self.run_section.append_log(
                self._t("👤 Human review enabled — dialog will appear after each agent.", "👤 人工审阅已启用，每个 Agent 完成后将弹出审阅对话框。"),
                "info",
            )
        intermediate_cb = self._make_review_callback() if human_review else None

        # Reset the Process Output agent header + history for this new run
        self.run_section.reset_agent_view()

        # Callback fired (from worker thread) just before each agent starts
        def _agent_start_cb(idx, total, agent_type, presenter):
            self.master.after(0, lambda: self.run_section.start_agent(idx, total, agent_type, presenter))

        # Callback fired (from worker thread) right after each agent returns its result
        def _agent_result_cb(idx, total, agent_type, result):
            self.master.after(0, lambda: self.run_section.show_agent_result(idx, total, agent_type, result))

        self.task_runner = TaskRunner(
            log_callback=self.run_section.queue_log,
            progress_callback=self.run_section.update_progress,
            status_callback=self._update_status,
            ui_after=self.master.after,
            backend=backend,
            api_key_override=api_key,
            api_base_url=api_base_url,
            use_reward_model=use_reward_model,
            kg_text=kg_text,
            kg_targets=kg_targets,
            intermediate_callback=intermediate_cb,
            agent_start_callback=_agent_start_cb,
            agent_result_callback=_agent_result_cb,
        )
        
        # 保存当前参数，供 on_complete 写记忆使用
        self._current_benchmark_dir = benchmark_dir
        self._current_param_combos = [
            "{} | tok:{} | {}|S{}|A{} | test:{} | {} | diag:{} | round:{}".format(
                c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8]
            )
            for c in param_combinations
        ]

        # 启动运行线程
        self.run_section.update_progress(0, 0, len(param_combinations))
        if self._current_mode == "single":
            if self._nav_cases:
                # file-nav mode: use current case from navigator
                raw = self._nav_cases[self._nav_idx]["data"]
                if isinstance(raw, dict):
                    patient_info = {k: v for k, v in raw.items() if v}
                else:
                    patient_info = {"_raw": str(raw)}
                name = self._nav_cases[self._nav_idx]["name"]
                self.run_section.append_log(
                    self._t(
                        f"📂 File case {self._nav_idx + 1}/{len(self._nav_cases)}  ·  {name}",
                        f"📂 文件病例 {self._nav_idx + 1}/{len(self._nav_cases)}  ·  {name}",
                    ), "info"
                )
            else:
                patient_info = self.patient_input_section.get_patient_info()
                if not patient_info:
                    messagebox.showerror(
                        self._t("Error", "错误"),
                        self._t("No patient info entered.", "手动输入模式下请至少填写一个字段。")
                    )
                    return
                self.run_section.append_log(
                    self._t(
                        f"✏️ Manual patient mode — fields: {list(patient_info.keys())}",
                        f"✏️ 手动病例模式 — 字段: {list(patient_info.keys())}",
                    ), "info"
                )
            case_name = (
                self._nav_cases[self._nav_idx]["name"]
                if self._nav_cases else ""
            )
            self.running_thread = threading.Thread(
                target=self._run_manual_thread,
                args=(patient_info, param_combinations, all_config_params, case_name),
                daemon=True,
            )
        else:
            self.running_thread = threading.Thread(
                target=self._run_thread,
                args=(benchmark_dir, param_combinations, all_config_params),
                daemon=True,
            )
        self.running_thread.start()
    
    def _run_manual_thread(self, patient_info, param_combinations, all_config_params, case_name=""):
        """手动病例模式运行线程"""
        orig_stdout = sys.stdout
        orig_stderr = sys.stderr
        writer = _QueueWriter(self.run_section.output_queue, orig_stdout)
        sys.stdout = writer
        sys.stderr = _QueueWriter(self.run_section.output_queue, orig_stderr)
        try:
            parallel_count = self.run_section.get_parallel_count()

            def on_complete(done, total, success, skipped, failed, was_stopped):
                self._on_run_complete(done, total, success, skipped, failed, was_stopped)

            self.task_runner.run_manual_case(
                patient_info=patient_info,
                param_combinations=param_combinations,
                all_config_params=all_config_params,
                parallel_count=parallel_count,
                on_complete=on_complete,
                case_name=case_name,
            )
        finally:
            writer.flush()
            sys.stdout = orig_stdout
            sys.stderr = orig_stderr

    def _run_thread(self, benchmark_dir, param_combinations, all_config_params):
        """运行线程（重定向 stdout/stderr 至过程输出面板）"""
        parallel_count = self.run_section.get_parallel_count()
        dataset_type = self.dir_section.get_dataset_type()

        orig_stdout = sys.stdout
        orig_stderr = sys.stderr
        writer = _QueueWriter(self.run_section.output_queue, orig_stdout)
        sys.stdout = writer
        sys.stderr = _QueueWriter(self.run_section.output_queue, orig_stderr)

        try:
            def on_complete(done, total, success, skipped, failed, was_stopped):
                self._on_run_complete(done, total, success, skipped, failed, was_stopped)

            self.task_runner.run(
                benchmark_dir,
                param_combinations,
                all_config_params,
                parallel_count,
                on_complete,
                dataset_type,
            )
        finally:
            writer.flush()
            sys.stdout = orig_stdout
            sys.stderr = orig_stderr
    
    def _update_status(self, combo: Optional[str], output: Optional[str], parallel: Optional[str]):
        """更新状态"""
        if combo is not None:
            self.run_section.current_combo_var.set(combo)
        if output is not None:
            self.run_section.current_output_var.set(output)
        if parallel is not None:
            self.run_section.parallel_status_var.set(parallel)
    
    def _on_run_complete(self, done, total, success, skipped, failed, was_stopped):
        """运行完成回调"""
        # 更新最终状态
        final_progress = (done / total) * 100 if total > 0 else 100
        self.master.after(0, lambda: self.run_section.update_progress(final_progress, done, total))
        self.master.after(0, lambda: self._update_status(self._t("Completed", "已完成"), "-", self._t("Stopped", "已停止")))

        # 单条模式：通知导航栏本次运行已结束
        if self._current_mode == "single" and self._nav_cases:
            self.master.after(0, self._nav_on_run_complete)

        # ── 保存到记忆 ───────────────────────────────────────────────
        stats = {"total": total, "success": success, "skipped": skipped, "failed": failed}
        log_content = self.run_section.log_text.get("1.0", tk.END).strip()
        label = build_entry_label(stats, self._current_param_combos, "")
        self.memory_manager.save_entry(
            label=label,
            dataset=self._current_benchmark_dir,
            dataset_type=self.dir_section.get_dataset_type(),
            stats=stats,
            param_combos=self._current_param_combos,
            log_content=log_content,
        )
        self.master.after(0, self.memory_section.refresh_list)
        
        # 日志
        self.run_section.queue_log("", None)
        self.run_section.queue_log("╔" + "═" * 60 + "╗", "header")
        self.run_section.queue_log(self._t("║  🏁 Run Complete!", "║  🏁 运行结束!"), "header")
        self.run_section.queue_log("╠" + "═" * 60 + "╣", "header")
        self.run_section.queue_log(self._t(f"║  📊 Total: {total}", f"║  📊 总任务: {total}"), "header")
        self.run_section.queue_log(self._t(f"║  ✅ Success: {success}", f"║  ✅ 成功: {success}"), "success")
        self.run_section.queue_log(self._t(f"║  ⏭️ Skipped: {skipped}", f"║  ⏭️ 跳过: {skipped}"), "info")
        self.run_section.queue_log(self._t(f"║  ❌ Failed: {failed}", f"║  ❌ 失败: {failed}"), "error" if failed > 0 else "info")
        self.run_section.queue_log("╚" + "═" * 60 + "╝", "header")
        
        # 弹窗
        if not was_stopped:
            self.master.after(0, lambda: messagebox.showinfo(
                self._t("Completed", "完成"),
                self._t(
                    f"All tasks completed!\n\nTotal: {total}\nSuccess: {success}\nSkipped: {skipped}\nFailed: {failed}",
                    f"所有任务已完成！\n\n总任务: {total}\n成功: {success}\n跳过: {skipped}\n失败: {failed}",
                )
            ))
        else:
            self.master.after(0, lambda: messagebox.showwarning(
                self._t("Stopped", "已停止"),
                self._t(f"Task stopped manually\n\nDone: {done}/{total}", f"任务已手动停止\n\n已完成: {done}/{total}")
            ))
    
    def stop_run(self):
        """停止运行"""
        if self.running_thread and self.running_thread.is_alive():
            if self.task_runner:
                self.task_runner.stop()
            self.run_section.queue_log(self._t("⚠️ Stop requested, waiting for current task...", "⚠️ 停止标记已设置，等待当前任务结束..."), "warning")
            self.master.after(0, lambda: self._update_status(self._t("Stopping...", "正在停止..."), None, None))
        else:
            self.run_section.append_log(self._t("No running task.", "当前没有在运行的任务。"), "info")
