"""组合生成器"""

from itertools import product
from typing import List, Tuple

from .constants import MODEL_SHORT_NAME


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
        round_num: int,
        dataset_type: str = "rare"
    ) -> str:
        """生成输出文件名"""
        debater_flag = str(structure)
        model_short = MODEL_SHORT_NAME.get(
            model_name,
            model_name.replace("-", "").replace(".", "")
        )
        if dataset_type == "question":
            return f"DMoA_{debater_flag}_{agent_count}_{combine}_{chain_option}_{model_short}_{token_num}_question_{round_num}(test{test_num}).json"
        normal_tag = "_challenge" if dataset_type in ("challenge", "normal") else ""
        return f"DMoA_{debater_flag}_{agent_count}_{combine}_{chain_option}_{model_short}_{token_num}{normal_tag}_{round_num}(test{test_num}).json"
    
    @staticmethod
    def generate_combinations(
        models: List[str],
        tokens: List[int],
        configs: List[Tuple[str, int, int]],
        tests: List[int],
        chains: List[str],
        rounds: List[int]
    ) -> List[Tuple]:
        """生成所有参数组合"""
        result = []
        for model, token, (combine, structure, agent_count), test, chain, round_num in product(
            models, tokens, configs, tests, chains, rounds
        ):
            result.append((model, token, combine, structure, agent_count, test, chain, round_num))
        return result
    
    @staticmethod
    def generate_preview_lines(combinations: List[Tuple], max_lines: int = 30, dataset_type: str = "rare") -> Tuple[List[str], int]:
        """生成预览行"""
        total = len(combinations)
        lines = []
        
        for i, combo in enumerate(combinations[:max_lines], 1):
            model, token, combine, structure, agent_count, test, chain, round_num = combo
            filename = CombinationGenerator.generate_output_name(
                model, token, combine, structure, agent_count, test, chain, round_num, dataset_type=dataset_type
            )
            struct_desc = "P" if structure == 1 else "P+D"
            lines.append(
                f"{i:2d}. [{combine}|S{structure}({struct_desc})|A{agent_count}|T{test}|R{round_num}] {filename}"
            )
        
        if total > max_lines:
            lines.append(f"... 还有 {total - max_lines} 个组合")
        
        return lines, total

