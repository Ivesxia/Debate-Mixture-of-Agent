"""任务执行器"""

import os
import json
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Dict, List, Optional, Tuple

from ..config.constants import DEFAULT_API_KEY, DEFAULT_BACKEND, MODEL_SHORT_NAME, QUESTION_OUTPUT_DIR
from .combination_generator import CombinationGenerator
from dmoa_shared.question_utils import (
    build_question_prompt,
    compute_cognitive_level_stats,
    extract_answer,
    is_question_correct,
    load_questions,
    question_get,
)

class UserAbortError(Exception):
    """由 intermediate_callback 抛出，用于从 ReviewDialog 立即中止当前 MoA 运行。"""


# 延迟导入 MoA
MoA = None


def get_moa_class():
    """延迟加载 MoA 类"""
    global MoA
    if MoA is None:
        from DMoA.MoA import MoA as MoAClass
        MoA = MoAClass
    return MoA


class TaskRunner:
    """任务执行器"""
    
    def __init__(
        self,
        log_callback: Callable[[str, Optional[str]], None],
        progress_callback: Callable[[float, int, int], None],
        status_callback: Callable[[str, str, str], None],
        ui_after: Callable,
        backend: str = DEFAULT_BACKEND,
        api_key_override: Optional[str] = None,
        api_base_url: Optional[str] = None,
        use_reward_model: bool = False,
        kg_text: str = "",
        kg_targets: Optional[set] = None,
        intermediate_callback: Optional[Callable] = None,
        agent_start_callback: Optional[Callable] = None,
        agent_result_callback: Optional[Callable] = None,
    ):
        self.log_callback = log_callback
        self.progress_callback = progress_callback
        self.status_callback = status_callback
        self.ui_after = ui_after

        # 根据 backend 选择合适的 API 密钥
        override_key = (api_key_override or "").strip()
        if override_key:
            self.api_key = override_key
        else:
            self.api_key = DEFAULT_API_KEY
        self.backend = backend
        self.api_base_url = (api_base_url or "").strip() or None

        self.use_reward_model = use_reward_model
        self.kg_text = kg_text.strip()
        self.kg_targets: set = kg_targets or set()
        self.intermediate_callback = intermediate_callback  # human-in-the-loop
        self.agent_start_callback = agent_start_callback
        self.agent_result_callback = agent_result_callback

        self.stop_flag = False
        self.executor: Optional[ThreadPoolExecutor] = None
        self.counter_lock = threading.Lock()
    
    def stop(self):
        """停止执行"""
        self.stop_flag = True
        if self.executor:
            self.executor.shutdown(wait=False, cancel_futures=True)

    # ── 手动病例模式 ───────────────────────────────────────────────────
    def run_manual_case(
        self,
        patient_info: Dict,
        param_combinations: List[Tuple],
        all_config_params: Dict,
        parallel_count: int,
        on_complete,
        output_dir: str = "results/manual_runs",
        case_name: str = "",
    ):
        """使用手动输入的病人信息，对每个参数组合运行一次 MoA（单病例模式）。"""
        import os as _os
        from datetime import datetime
        _os.makedirs(output_dir, exist_ok=True)

        self.stop_flag = False
        total = len(param_combinations)
        done, success, skipped, failed = [0], [0], [0], [0]

        self.log_callback(f"📋 手动病例模式 — 共 {total} 个参数组合", "header")
        self.log_callback(f"  字段: {list(patient_info.keys())}", "info")
        self.log_callback("", None)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name_prefix = case_name if case_name else f"manual_{timestamp}"

        for idx, combo in enumerate(param_combinations, 1):
            if self.stop_flag:
                self.log_callback("🛑 检测到停止信号", "error")
                break

            (model_name, token_num, combine, structure, agent_count,
             test_num, chain_option, diagnosis_count, round_num) = combo

            config_key = f"{combine}_s{structure}_a{agent_count}"
            agent_params = all_config_params.get(config_key)
            if not agent_params:
                self.log_callback(f"⚠️ 找不到配置 {config_key}，跳过", "warning")
                continue

            agent_type_list      = agent_params["agent_type_list"]
            presenter_model_list = agent_params["presenter_model_list"]
            debate_model_list    = agent_params["debate_model_list"]
            if_single_chain      = (chain_option == "chain")

            output_name = CombinationGenerator.generate_output_name(
                model_name, token_num, combine, structure, agent_count,
                test_num, chain_option, diagnosis_count, round_num,
                dataset_type="rare", use_reward_model=self.use_reward_model,
            )
            output_path = _os.path.join(output_dir, f"{name_prefix}_{output_name}")

            model_short = MODEL_SHORT_NAME.get(model_name, model_name)
            self.ui_after(0, lambda c=f"[{idx}/{total}] {combine}|S{structure}|A{agent_count} | {model_short}",
                          o=output_name: self.status_callback(c, o, None))
            self._log_combo_header(idx, total, combine, structure,
                                   "P" if structure == 1 else "P+D",
                                   agent_count, diagnosis_count, round_num,
                                   model_short, token_num, test_num, chain_option, output_name)

            start_time = time.time()
            try:
                if "_raw" in patient_info:
                    # 未拆分：所有 agent 收到完整原始文本
                    raw_text = patient_info["_raw"]
                    patient_info_list = self._inject_kg_list([raw_text] * len(agent_type_list))
                    follow_up_for_agg = self._inject_kg(raw_text, "aggregator")
                else:
                    # 已拆分：按字段映射分配给各 agent
                    patient_info_list = self._inject_kg_list(
                        self._build_patient_info_list(patient_info, agent_type_list)
                    )
                    follow_up_for_agg = self._inject_kg(patient_info, "aggregator")

                MoAClass = get_moa_class()
                moa = MoAClass(
                    api_key=self.api_key,
                    backend=self.backend,
                    api_base_url=self.api_base_url,
                    aggregator_model_name=model_name,
                    patient_info_list=patient_info_list,
                    aggregator_token_number=token_num,
                    agent_type_list=agent_type_list,
                    presenter_model_list=presenter_model_list,
                    debate_model_list=debate_model_list,
                    if_single_chain=if_single_chain,
                    all_patient_info=follow_up_for_agg,
                    dataset_type="rare",
                    use_reward_model=self.use_reward_model,
                    diagnosis_count=diagnosis_count,
                    round_num=round_num,
                )
                result = moa.get_result(intermediate_callback=self.intermediate_callback,
                                       agent_start_callback=self.agent_start_callback,
                                       agent_result_callback=self.agent_result_callback)
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump({"patient_info": patient_info, "result": result}, f,
                              ensure_ascii=False, indent=2)
                elapsed = time.time() - start_time
                done[0] += 1
                success[0] += 1
                self.log_callback(
                    f"  ✅ 组合 {idx}/{total} 完成 ({elapsed:.1f}s) → {output_path}", "success")
            except UserAbortError:
                elapsed = time.time() - start_time
                done[0] += 1
                failed[0] += 1
                self.stop_flag = True
                self.log_callback(
                    f"  🛑 组合 {idx}/{total} 已被用户中止 ({elapsed:.1f}s)", "warning")
            except Exception as e:
                elapsed = time.time() - start_time
                done[0] += 1
                failed[0] += 1
                self.log_callback(
                    f"  ❌ 组合 {idx}/{total} 失败: {str(e)[:100]}", "error")

            progress = done[0] / total * 100
            self.ui_after(0, lambda p=progress, d=done[0], t=total:
                          self.progress_callback(p, d, t))

        on_complete(done[0], total, success[0], skipped[0], failed[0], self.stop_flag)
    
    def run(
        self,
        benchmark_dir: str,
        param_combinations: List[Tuple],
        all_config_params: Dict,
        parallel_count: int,
        on_complete: Callable,
        dataset_type: str = None,
    ):
        """执行任务"""
        self.stop_flag = False

        if dataset_type is None:
            dataset_type = self._detect_dataset_type(benchmark_dir)  # rare | challenge
        elif dataset_type == "normal":
            dataset_type = "challenge"

        if dataset_type == "question":
            self._run_question_dataset(
                benchmark_dir,
                param_combinations,
                all_config_params,
                parallel_count,
                on_complete
            )
            return
        
        folders = [
            f for f in os.listdir(benchmark_dir)
            if os.path.isdir(os.path.join(benchmark_dir, f))
        ]
        folders.sort()
        total_folders = len(folders)
        total_combinations = len(param_combinations)
        total_tasks = total_folders * total_combinations
        
        self.log_callback(f"📁 扫描到 {total_folders} 个文件夹", "info")
        self.log_callback(f"🔢 参数组合数: {total_combinations}", "info")
        self.log_callback(f"📊 总任务数: {total_tasks}", "info")
        self.log_callback(f"⚡ 并行数: {parallel_count}", "info")
        self.log_callback("", None)
        
        done_tasks = [0]
        skipped_tasks = [0]
        failed_tasks = [0]
        
        def update_ui_progress():
            current_progress = (done_tasks[0] / total_tasks) * 100 if total_tasks > 0 else 0
            self.ui_after(0, lambda: self.progress_callback(current_progress, done_tasks[0], total_tasks))
            self.ui_after(0, lambda: self.status_callback(
                None, None,
                f"完成: {done_tasks[0]} | 跳过: {skipped_tasks[0]} | 失败: {failed_tasks[0]}"
            ))
        
        for combo_idx, combo in enumerate(param_combinations, 1):
            if self.stop_flag:
                self.log_callback("🛑 检测到停止信号，提前结束", "error")
                break
            
            (
                model_name,
                token_num,
                combine,
                structure,
                agent_count,
                test_num,
                chain_option,
                diagnosis_count,
                round_num,
            ) = combo
            
            config_key = f"{combine}_s{structure}_a{agent_count}"
            agent_params = all_config_params.get(config_key)
            
            if not agent_params:
                self.log_callback(f"⚠️ 找不到配置 {config_key}，跳过", "warning")
                continue
            
            if dataset_type == "challenge":
                # challenge_dataset 仅使用 All_info_agent，长度与 presenter 列表对齐
                agent_type_list = ["All_info_agent"] * len(agent_params["presenter_model_list"])
            else:
                agent_type_list = agent_params["agent_type_list"]
            presenter_model_list = agent_params["presenter_model_list"]
            debate_model_list = agent_params["debate_model_list"]
            if_single_chain = (chain_option == "chain")
            
            output_name = CombinationGenerator.generate_output_name(
                model_name,
                token_num,
                combine,
                structure,
                agent_count,
                test_num,
                chain_option,
                diagnosis_count,
                round_num,
                dataset_type=dataset_type,
                use_reward_model=self.use_reward_model,
            )
            model_short = MODEL_SHORT_NAME.get(model_name, model_name.replace("-", "").replace(".", ""))
            
            # 更新 UI
            struct_desc = "P" if structure == 1 else "P+D"
            combo_info = (
                f"[{combo_idx}/{total_combinations}] {combine}|S{structure}({struct_desc})|"
                f"A{agent_count}|T{test_num}|D{diagnosis_count}|R{round_num} | {model_short} | Tok:{token_num}"
            )
            self.ui_after(0, lambda c=combo_info, o=output_name: self.status_callback(c, o, None))
            
            # 日志
            self._log_combo_header(combo_idx, total_combinations, combine, structure, struct_desc,
                                   agent_count, diagnosis_count, round_num, model_short, token_num, test_num,
                                   chain_option, output_name)
            
            # 准备任务
            tasks = self._prepare_tasks(
                folders, benchmark_dir, output_name, model_name, token_num,
                agent_type_list, presenter_model_list, debate_model_list,
                if_single_chain, total_folders, combo_idx, total_combinations,
                dataset_type, diagnosis_count, round_num
            )
            
            # 并行处理
            combo_start_time = time.time()
            
            with ThreadPoolExecutor(max_workers=parallel_count) as self.executor:
                futures = {self.executor.submit(self._process_single_task, task): task for task in tasks}
                
                for future in as_completed(futures):
                    if self.stop_flag:
                        break
                    
                    result = future.result()
                    if result is None:
                        continue
                    
                    status, folder_name, folder_idx, total_folders, elapsed, error_msg, out_name, c_idx = result
                    
                    with self.counter_lock:
                        done_tasks[0] += 1

                        if status == "success":
                            self.log_callback(
                                f"  ✅ [{folder_idx}/{total_folders}] {folder_name} - 完成 ({elapsed:.1f}s)",
                                "success"
                            )
                        elif status == "skipped":
                            skipped_tasks[0] += 1
                            self.log_callback(
                                f"  ⏭️ [{folder_idx}/{total_folders}] {folder_name} - {error_msg}，跳过",
                                "info"
                            )
                        elif status == "aborted":
                            failed_tasks[0] += 1
                            self.log_callback(
                                f"  🛑 [{folder_idx}/{total_folders}] {folder_name} - 已被用户中止",
                                "warning"
                            )
                        elif status == "failed":
                            failed_tasks[0] += 1
                            self.log_callback(
                                f"  ❌ [{folder_idx}/{total_folders}] {folder_name} - 失败: {error_msg}",
                                "error"
                            )

                        update_ui_progress()
            
            combo_elapsed = time.time() - combo_start_time
            if not self.stop_flag:
                self.log_callback(f"📌 组合 {combo_idx} 完成，耗时: {combo_elapsed:.1f}s", "header")
        
        # 最终统计
        success_count = done_tasks[0] - skipped_tasks[0] - failed_tasks[0]
        on_complete(done_tasks[0], total_tasks, success_count, skipped_tasks[0], failed_tasks[0], self.stop_flag)
    
    def _log_combo_header(self, combo_idx, total_combinations, combine, structure, struct_desc,
                          agent_count, diagnosis_count, round_num, model_short, token_num, test_num,
                          chain_option, output_name):
        """记录组合头部日志"""
        self.log_callback("", None)
        self.log_callback("╔" + "═" * 80 + "╗", "header")
        self.log_callback(
            f"║  📋 组合 {combo_idx}/{total_combinations}: {combine} | 结构{structure}({struct_desc}) | {agent_count}Agents | Diag{diagnosis_count} | Round{round_num}",
            "header"
        )
        self.log_callback("╠" + "═" * 80 + "╣", "header")
        self.log_callback(
            f"║  🤖 Aggregator: {model_short}  |  🔢 Token(all roles): {token_num}  |  🧪 Test: {test_num}  |  🔗 {chain_option}  |  🩺 Diag: {diagnosis_count}  |  🔄 Interact Round: {round_num}",
            "header"
        )
        self.log_callback("╠" + "═" * 80 + "╣", "header")
        self.log_callback(f"║  📄 输出: {output_name}", "header")
        self.log_callback("╚" + "═" * 80 + "╝", "header")
    
    def _prepare_tasks(self, folders, benchmark_dir, output_name, model_name, token_num,
                       agent_type_list, presenter_model_list, debate_model_list,
                       if_single_chain, total_folders, combo_idx, total_combinations,
                       dataset_type, diagnosis_count, round_num):
        """准备任务列表"""
        tasks = []
        for folder_idx, folder_name in enumerate(folders, 1):
            folder_path = os.path.join(benchmark_dir, folder_name)
            if dataset_type == "challenge":
                file_path = os.path.join(folder_path, 'initial_information.json')  # 作为存在性检查
            else:
                file_path = os.path.join(folder_path, 'patient_info.json')
            output_path = os.path.join(folder_path, output_name)
            
            task_info = (
                folder_idx, folder_name, folder_path, file_path, output_path,
                output_name, model_name, token_num, agent_type_list,
                presenter_model_list, debate_model_list, if_single_chain,
                total_folders, combo_idx, total_combinations, dataset_type, diagnosis_count, round_num
            )
            tasks.append(task_info)
        return tasks
    
    def _process_single_task(self, task_info):
        """处理单个任务"""
        if self.stop_flag:
            return None

        (folder_idx, folder_name, folder_path, file_path, output_path,
         output_name, model_name, token_num, agent_type_list,
         presenter_model_list, debate_model_list, if_single_chain,
         total_folders, combo_idx, total_combinations, dataset_type, diagnosis_count, round_num) = task_info

        start_time = time.time()

        try:
            if os.path.exists(output_path):
                elapsed = time.time() - start_time
                return ("skipped", folder_name, folder_idx, total_folders, elapsed, "已存在", output_name, combo_idx)

            if not os.path.exists(file_path):
                elapsed = time.time() - start_time
                miss_reason = "缺少patient_info.json" if dataset_type == "rare" else "缺少challenge数据文件"
                return ("skipped", folder_name, folder_idx, total_folders, elapsed, miss_reason, output_name, combo_idx)

            if dataset_type == "challenge":
                follow_up_dict = self._load_normal_follow_up(folder_path)
                follow_up_text = self._format_follow_up_text(follow_up_dict)
                # challenge 模式强制 All_info_agent，仅一个整体文本输入
                patient_info_list = [follow_up_text] * len(agent_type_list)
                follow_up = follow_up_text
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    total_patient_info = json.load(f)
                    follow_up = total_patient_info.get('Follow-up Presentation', {})
                    if isinstance(follow_up, str):
                        follow_up = json.loads(follow_up)

                    patient_info_list = self._build_patient_info_list(follow_up, agent_type_list)

            # KG 注入
            patient_info_list = self._inject_kg_list(patient_info_list)
            follow_up_for_agg = self._inject_kg(follow_up, "aggregator")

            MoAClass = get_moa_class()
            moa = MoAClass(
                api_key=self.api_key,
                backend=self.backend,
                api_base_url=self.api_base_url,
                aggregator_model_name=model_name,
                patient_info_list=patient_info_list,
                aggregator_token_number=token_num,
                agent_type_list=agent_type_list,
                presenter_model_list=presenter_model_list,
                debate_model_list=debate_model_list,
                if_single_chain=if_single_chain,
                all_patient_info=follow_up_for_agg,
                dataset_type=dataset_type,
                use_reward_model=self.use_reward_model,
                diagnosis_count=diagnosis_count,
                round_num=round_num,
            )
            
            result = moa.get_result(intermediate_callback=self.intermediate_callback,
                                   agent_start_callback=self.agent_start_callback,
                                       agent_result_callback=self.agent_result_callback)

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump({"result": result}, f, ensure_ascii=False, indent=2)

            elapsed = time.time() - start_time
            return ("success", folder_name, folder_idx, total_folders, elapsed, None, output_name, combo_idx)

        except UserAbortError:
            self.stop_flag = True
            elapsed = time.time() - start_time
            return ("aborted", folder_name, folder_idx, total_folders, elapsed, "User aborted", output_name, combo_idx)

        except Exception as e:
            elapsed = time.time() - start_time
            return ("failed", folder_name, folder_idx, total_folders, elapsed, str(e)[:80], output_name, combo_idx)

    # ── KG 注入 ────────────────────────────────────────────────────────
    def _inject_kg(self, info, target_key: str):
        """将 KG 文本注入到 patient_info（dict 或 str）中。"""
        if not self.kg_text or target_key not in self.kg_targets:
            return info
        kg_prefix = f"[Knowledge Graph]\n{self.kg_text}\n\n"
        if isinstance(info, dict):
            return {"Knowledge Graph": self.kg_text, **info}
        return kg_prefix + str(info)

    def _inject_kg_list(self, info_list: list) -> list:
        """对 patient_info_list 中的每个条目注入 KG（presenter 目标）。"""
        if not self.kg_text or "presenter" not in self.kg_targets:
            return info_list
        return [self._inject_kg(item, "presenter") for item in info_list]

    def _build_patient_info_list(self, follow_up: Dict, agent_type_list: List[str]) -> List[Dict]:
        """根据agent_type_list构建对应的patient_info_list

        映射关系：
        - Basic_agent: Basic Information, Physical Examination
        - Clinical_agent: Past Medical History
        - Test_agent: Clinical Presentation, Initial Test Results, Further Diagnostic Tests
        - All_info_agent: 所有6个字段
        """
        agent_field_map = {
            "Basic_agent": ["Basic Information", "Physical Examination"],
            "Clinical_agent": ["Past Medical History"],
            "Test_agent": ["Clinical Presentation", "Initial Test Results", "Further Diagnostic Tests"],
            "All_info_agent": [
                "Basic Information", "Physical Examination",
                "Past Medical History",
                "Clinical Presentation", "Initial Test Results", "Further Diagnostic Tests"
            ],
        }

        patient_info_list = []
        for agent_type in agent_type_list:
            fields = agent_field_map.get(agent_type, [])
            patient_info = {}
            for field in fields:
                if field in follow_up:
                    patient_info[field] = follow_up[field]
            patient_info_list.append(patient_info)

        return patient_info_list

    def _load_normal_follow_up(self, folder_path: str) -> Dict:
        """从 challenge_dataset 组装与 rare_dataset 对齐的字段"""
        def load_json(name):
            path = os.path.join(folder_path, name)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return None

        follow_up = {}

        init = load_json('initial_information.json') or {}
        basic_info = init.get('initial_information') if isinstance(init, dict) else None
        if basic_info:
            follow_up["Basic Information"] = basic_info

        mh_json = load_json('medical_history.json') or {}
        mh = mh_json.get('medical_history', mh_json) if isinstance(mh_json, dict) else {}
        clinical_parts = []
        if isinstance(mh, dict):
            for key in ["chief_complaint", "history_of_present_illness", "social_history", "family_history"]:
                val = mh.get(key)
                if val:
                    clinical_parts.append(f"{key}: {val}")
            if clinical_parts:
                follow_up["Clinical Presentation"] = " | ".join(clinical_parts)
            pmh = mh.get("past_medical_history")
            if pmh:
                follow_up["Past Medical History"] = pmh

        pe_json = load_json('physical_examination.json') or {}
        pe_list = pe_json.get('physical_examinations') if isinstance(pe_json, dict) else None
        if pe_list:
            findings = []
            for pe in pe_list:
                if not isinstance(pe, dict):
                    continue
                vs = pe.get("vital_signs")
                if isinstance(vs, dict):
                    vs_str = ", ".join([f"{k}: {v}" for k, v in vs.items() if v and v != "Not specified"])
                    if vs_str:
                        findings.append(f"Vitals({pe.get('date','')}): {vs_str}")
                elif vs:
                    findings.append(f"Vitals({pe.get('date','')}): {vs}")
                rel = pe.get("relevant_findings")
                if rel:
                    if isinstance(rel, list):
                        findings.extend(rel)
                    else:
                        findings.append(str(rel))
            if findings:
                follow_up["Physical Examination"] = "; ".join(findings)

        dt_json = load_json('diagnostic_test.json') or {}
        if isinstance(dt_json, dict):
            labs = dt_json.get("laboratory_examinations", [])
            if labs:
                lab_lines = []
                for lab in labs:
                    if not isinstance(lab, dict):
                        continue
                    name = lab.get("procedure_name", "Lab")
                    find = lab.get("findings", "")
                    lab_lines.append(f"{name}: {find}")
                if lab_lines:
                    follow_up["Initial Test Results"] = "; ".join(lab_lines)

            further_lines = []
            for key in ["radiographic_examinations", "other_examinations"]:
                exams = dt_json.get(key, [])
                for ex in exams:
                    if not isinstance(ex, dict):
                        continue
                    name = ex.get("procedure_name", "Exam")
                    find = ex.get("findings", "")
                    further_lines.append(f"{name}: {find}")
            if further_lines:
                follow_up["Further Diagnostic Tests"] = "; ".join(further_lines)

        return follow_up

    def _format_follow_up_text(self, follow_up: Dict) -> str:
        """将组装的随访信息转为扁平文本，供 All_info_agent/aggregator 使用"""
        lines = []
        for key in [
            "Basic Information",
            "Physical Examination",
            "Past Medical History",
            "Clinical Presentation",
            "Initial Test Results",
            "Further Diagnostic Tests",
        ]:
            if key in follow_up and follow_up[key]:
                lines.append(f"{key}: {follow_up[key]}")
        return "\n".join(lines)

    # ==================== Question Dataset Support ====================
    def _load_questions(self, file_path: str):
        """加载问题集"""
        return load_questions(file_path)

    def _build_question_prompt(self, question):
        """构建问题提示词"""
        return build_question_prompt(question, include_options=True)

    def _write_question_output(self, output_path: str, model_name: str, results: List[Dict]):
        """写入问题集结果"""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        correct = sum(1 for r in results if r.get("is_correct", False))
        accuracy = round(correct / len(results) * 100, 2) if results else 0.0
        summary = {
            "total": len(results),
            "correct": correct,
            "accuracy": accuracy,
            "by_cognitive_level": compute_cognitive_level_stats(results)
        }
        payload = {
            "model": model_name,
            "provider": self.backend,
            "total": len(results),
            "correct": correct,
            "results": results,
            "summary": summary
        }
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def _process_single_question(self, question_idx: int, question, model_name: str, token_num: int,
                                 agent_type_list: List[str], presenter_model_list: List[str],
                                 debate_model_list: List[str], if_single_chain: bool,
                                 diagnosis_count: int, round_num: int):
        """处理单个问题"""
        if self.stop_flag:
            return None
        start_time = time.time()
        try:
            prompt = self._build_question_prompt(question)
            patient_info_list = self._inject_kg_list([prompt] * len(agent_type_list))
            all_info = self._inject_kg(prompt, "aggregator")

            MoAClass = get_moa_class()
            moa = MoAClass(
                api_key=self.api_key,
                backend=self.backend,
                api_base_url=self.api_base_url,
                aggregator_model_name=model_name,
                patient_info_list=patient_info_list,
                aggregator_token_number=token_num,
                agent_type_list=agent_type_list,
                presenter_model_list=presenter_model_list,
                debate_model_list=debate_model_list,
                if_single_chain=if_single_chain,
                all_patient_info=all_info,
                dataset_type="question",
                use_reward_model=self.use_reward_model,
                diagnosis_count=diagnosis_count,
                round_num=round_num,
            )

            response = moa.get_result(intermediate_callback=self.intermediate_callback,
                                     agent_start_callback=self.agent_start_callback,
                                       agent_result_callback=self.agent_result_callback)

            predicted = extract_answer(response)
            is_correct = is_question_correct(predicted, question)

            result = {
                "question_idx": question_idx + 1,
                "question": question_get(question, "question", ""),
                "predicted": predicted,
                "correct": question_get(question, "answer", ""),
                "is_correct": is_correct,
                "response": response,
                "domain": question_get(question, "blueprint_domain", "unknown"),
                "source_lang": question_get(question, "source_lang", "unknown"),
                "cognitive_level": question_get(question, "cognitive_level", "unknown"),
                "case_like": question_get(question, "case_like", False)
            }

            elapsed = time.time() - start_time
            return ("success", question_idx, elapsed, result, None)

        except UserAbortError:
            self.stop_flag = True
            elapsed = time.time() - start_time
            result = {
                "question_idx": question_idx + 1,
                "question": question_get(question, "question", ""),
                "predicted": "ABORTED",
                "correct": question_get(question, "answer", ""),
                "is_correct": False,
                "error": "User aborted",
                "domain": question_get(question, "blueprint_domain", "unknown"),
                "source_lang": question_get(question, "source_lang", "unknown")
            }
            return ("aborted", question_idx, elapsed, result, "User aborted")

        except Exception as e:
            elapsed = time.time() - start_time
            result = {
                "question_idx": question_idx + 1,
                "question": question_get(question, "question", ""),
                "predicted": "ERROR",
                "correct": question_get(question, "answer", ""),
                "is_correct": False,
                "error": str(e),
                "domain": question_get(question, "blueprint_domain", "unknown"),
                "source_lang": question_get(question, "source_lang", "unknown")
            }
            return ("failed", question_idx, elapsed, result, str(e)[:80])

    def _run_question_dataset(self, question_file: str, param_combinations: List[Tuple],
                              all_config_params: Dict, parallel_count: int, on_complete: Callable):
        """运行 question_dataset"""
        questions = self._load_questions(question_file)
        total_questions = len(questions)
        total_combinations = len(param_combinations)
        total_tasks = total_questions * total_combinations

        self.log_callback(f"📄 加载问题数: {total_questions}", "info")
        self.log_callback(f"🔢 参数组合数: {total_combinations}", "info")
        self.log_callback(f"📊 总任务数: {total_tasks}", "info")
        self.log_callback(f"⚡ 并行数: {parallel_count}", "info")
        self.log_callback("", None)

        done_tasks = [0]
        skipped_tasks = [0]
        failed_tasks = [0]

        def update_ui_progress():
            current_progress = (done_tasks[0] / total_tasks) * 100 if total_tasks > 0 else 0
            self.ui_after(0, lambda: self.progress_callback(current_progress, done_tasks[0], total_tasks))
            self.ui_after(0, lambda: self.status_callback(
                None, None,
                f"完成: {done_tasks[0]} | 跳过: {skipped_tasks[0]} | 失败: {failed_tasks[0]}"
            ))

        output_dir = QUESTION_OUTPUT_DIR
        os.makedirs(output_dir, exist_ok=True)

        for combo_idx, combo in enumerate(param_combinations, 1):
            if self.stop_flag:
                self.log_callback("🛑 检测到停止信号，提前结束", "error")
                break

            (
                model_name,
                token_num,
                combine,
                structure,
                agent_count,
                test_num,
                chain_option,
                diagnosis_count,
                round_num,
            ) = combo
            config_key = f"{combine}_s{structure}_a{agent_count}"
            agent_params = all_config_params.get(config_key)

            if not agent_params:
                self.log_callback(f"⚠️ 找不到配置 {config_key}，跳过", "warning")
                continue

            agent_type_list = agent_params["agent_type_list"]
            presenter_model_list = agent_params["presenter_model_list"]
            debate_model_list = agent_params["debate_model_list"]
            if_single_chain = (chain_option == "chain")

            output_name = CombinationGenerator.generate_output_name(
                model_name,
                token_num,
                combine,
                structure,
                agent_count,
                test_num,
                chain_option,
                diagnosis_count,
                round_num,
                dataset_type="question",
                use_reward_model=self.use_reward_model,
            )
            output_path = os.path.join(output_dir, output_name)

            model_short = MODEL_SHORT_NAME.get(model_name, model_name.replace("-", "").replace(".", ""))
            struct_desc = "P" if structure == 1 else "P+D"
            combo_info = (
                f"[{combo_idx}/{total_combinations}] {combine}|S{structure}({struct_desc})|"
                f"A{agent_count}|T{test_num}|D{diagnosis_count}|R{round_num} | {model_short} | Tok:{token_num}"
            )
            self.ui_after(0, lambda c=combo_info, o=output_name: self.status_callback(c, o, None))

            self._log_combo_header(combo_idx, total_combinations, combine, structure, struct_desc,
                                   agent_count, diagnosis_count, round_num, model_short, token_num, test_num,
                                   chain_option, output_name)

            if os.path.exists(output_path):
                with self.counter_lock:
                    skipped_tasks[0] += total_questions
                    done_tasks[0] += total_questions
                self.log_callback(f"⏭️ 输出已存在: {output_name}，跳过本组合", "info")
                update_ui_progress()
                continue

            results: List[Optional[Dict]] = [None] * total_questions
            combo_start_time = time.time()

            with ThreadPoolExecutor(max_workers=parallel_count) as self.executor:
                futures = {
                    self.executor.submit(
                        self._process_single_question,
                        idx, question, model_name, token_num,
                        agent_type_list, presenter_model_list, debate_model_list, if_single_chain, diagnosis_count, round_num
                    ): idx
                    for idx, question in enumerate(questions)
                }

                for future in as_completed(futures):
                    if self.stop_flag:
                        break

                    result_payload = future.result()
                    if result_payload is None:
                        continue

                    status, q_idx, elapsed, result, error_msg = result_payload
                    results[q_idx] = result

                    with self.counter_lock:
                        done_tasks[0] += 1
                        if status == "success":
                            self.log_callback(
                                f"  ✅ [{q_idx + 1}/{total_questions}] 题目 - 完成 ({elapsed:.1f}s)",
                                "success"
                            )
                        elif status == "aborted":
                            failed_tasks[0] += 1
                            self.log_callback(
                                f"  🛑 [{q_idx + 1}/{total_questions}] 题目 - 已被用户中止",
                                "warning"
                            )
                        else:
                            failed_tasks[0] += 1
                            self.log_callback(
                                f"  ❌ [{q_idx + 1}/{total_questions}] 题目 - 失败: {error_msg}",
                                "error"
                            )
                        update_ui_progress()

            final_results = [r for r in results if r is not None]
            if final_results:
                self._write_question_output(output_path, model_name, final_results)

            combo_elapsed = time.time() - combo_start_time
            if not self.stop_flag:
                self.log_callback(f"📌 组合 {combo_idx} 完成，耗时: {combo_elapsed:.1f}s", "header")

        success_count = done_tasks[0] - skipped_tasks[0] - failed_tasks[0]
        on_complete(done_tasks[0], total_tasks, success_count, skipped_tasks[0], failed_tasks[0], self.stop_flag)

    def _detect_dataset_type(self, benchmark_dir: str) -> str:
        """尝试判断数据集类型：rare|challenge"""
        if os.path.isfile(benchmark_dir):
            if benchmark_dir.lower().endswith((".jsonl", ".json")):
                return "question"
        try:
            folders = sorted(
                [f for f in os.listdir(benchmark_dir) if os.path.isdir(os.path.join(benchmark_dir, f))]
            )
            for folder in folders:
                fp = os.path.join(benchmark_dir, folder)
                if os.path.exists(os.path.join(fp, 'patient_info.json')):
                    return "rare"
                if os.path.exists(os.path.join(fp, 'initial_information.json')):
                    return "challenge"
        except Exception:
            pass
        return "rare"

























