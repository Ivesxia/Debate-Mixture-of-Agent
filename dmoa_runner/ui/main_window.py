"""主窗口模块"""

import threading
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

from ..core.task_runner import TaskRunner
from ..core.combination_generator import CombinationGenerator
from ..utils.helpers import validate_params, validate_directory

from .components import CollapsibleFrame
from .sections import (
    ParamsSection,
    AgentSection,
    PreviewSection,
    DirSection,
    RunSection,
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
    
    def _build_ui(self):
        """构建 UI"""
        # 目录选择区
        self.dir_section_frame = CollapsibleFrame(
            self.scroll_frame,
            title=self._t("📁 Dataset", "📁 数据目录")
        )
        self.dir_section_frame.pack(fill="x", padx=10, pady=5)
        self.dir_section = DirSection(self.dir_section_frame.content, on_change_callback=self._on_dir_change, lang=self.lang)
        self.dir_section.build()
        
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
    
    def start_run(self):
        """开始运行"""
        if self.running_thread and self.running_thread.is_alive():
            messagebox.showinfo(self._t("Info", "提示"), self._t("A run is already in progress", "运行已在进行中"))
            return
        
        # 验证目录/文件
        benchmark_dir = self.dir_section.get_benchmark_dir()
        dataset_type = self.dir_section.get_dataset_type()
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

        self.task_runner = TaskRunner(
            log_callback=self.run_section.queue_log,
            progress_callback=self.run_section.update_progress,
            status_callback=self._update_status,
            ui_after=self.master.after,
            backend=backend,
            api_key_override=api_key,
            api_base_url=api_base_url,
            use_reward_model=use_reward_model,
        )
        
        # 启动运行线程
        self.run_section.update_progress(0, 0, len(param_combinations))
        self.running_thread = threading.Thread(
            target=self._run_thread,
            args=(benchmark_dir, param_combinations, all_config_params),
            daemon=True
        )
        self.running_thread.start()
    
    def _run_thread(self, benchmark_dir, param_combinations, all_config_params):
        """运行线程"""
        parallel_count = self.run_section.get_parallel_count()
        dataset_type = self.dir_section.get_dataset_type()
        
        def on_complete(done, total, success, skipped, failed, was_stopped):
            self._on_run_complete(done, total, success, skipped, failed, was_stopped)
        
        self.task_runner.run(
            benchmark_dir,
            param_combinations,
            all_config_params,
            parallel_count,
            on_complete,
            dataset_type
        )
    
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
