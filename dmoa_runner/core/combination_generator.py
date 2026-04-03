"""组合生成器"""

from itertools import product
from typing import List, Tuple

from ..config.constants import MODEL_SHORT_NAME


class CombinationGenerator:
    """参数组合生成器"""
    
    @staticmethod
    def generate_output_name(
        model_name: str,
        token_num: int,
        combine: str,
        structure: int,
        agent_count: int,
        test_num: int,
        chain_option: str,
        diagnosis_count: int,
        round_num: int,
        dataset_type: str = "rare",
        use_reward_model: bool = False,
    ) -> str:
        """生成输出文件名"""
        debater_flag = str(structure)
        model_short = MODEL_SHORT_NAME.get(
            model_name,
            model_name.replace("-", "").replace(".", "")
        )
        reward_tag = "_rm" if use_reward_model else ""
        diagnose_tag = f"diag{diagnosis_count}"
        round_tag = f"r{round_num}"
        if dataset_type == "question":
            return (
                f"DMoA_{debater_flag}_{agent_count}_{combine}_{chain_option}_{model_short}_{token_num}"
                f"_question_{diagnose_tag}_{round_tag}{reward_tag}(test{test_num}).json"
            )
        normal_tag = "_challenge" if dataset_type in ("challenge", "normal") else ""
        return (
            f"DMoA_{debater_flag}_{agent_count}_{combine}_{chain_option}_{model_short}_{token_num}"
            f"{normal_tag}_{diagnose_tag}_{round_tag}{reward_tag}(test{test_num}).json"
        )
    
    @staticmethod
    def generate_combinations(
        models: List[str],
        tokens: List[int],
        configs: List[Tuple[str, int, int]],
        tests: List[int],
        chains: List[str],
        diagnosis_counts: List[int],
        round_nums: List[int],
    ) -> List[Tuple]:
        """生成所有参数组合"""
        result = []
        for model, token, (combine, structure, agent_count), test, chain, diagnosis_count, round_num in product(
            models, tokens, configs, tests, chains, diagnosis_counts, round_nums
        ):
            result.append((model, token, combine, structure, agent_count, test, chain, diagnosis_count, round_num))
        return result
    
    @staticmethod
    def generate_preview_lines(
        combinations: List[Tuple],
        max_lines: int = 30,
        dataset_type: str = "rare",
        use_reward_model: bool = False,
    ) -> Tuple[List[str], int]:
        """生成预览行"""
        total = len(combinations)
        lines = []
        
        for i, combo in enumerate(combinations[:max_lines], 1):
            model, token, combine, structure, agent_count, test, chain, diagnosis_count, round_num = combo
            filename = CombinationGenerator.generate_output_name(
                model,
                token,
                combine,
                structure,
                agent_count,
                test,
                chain,
                diagnosis_count,
                round_num,
                dataset_type=dataset_type,
                use_reward_model=use_reward_model,
            )
            struct_desc = "P" if structure == 1 else "P+D"
            lines.append(
                f"{i:2d}. [{combine}|S{structure}({struct_desc})|A{agent_count}|T{test}|Diag{diagnosis_count}|Round{round_num}] {filename}"
            )
        
        if total > max_lines:
            lines.append(f"... 还有 {total - max_lines} 个组合")
        
        return lines, total


