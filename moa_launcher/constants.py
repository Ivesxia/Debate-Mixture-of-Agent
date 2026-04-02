"""常量定义模块"""

# Agent 类型
AGENT_TYPES = ["All_info_agent", "Basic_agent", "Clinical_agent", "Test_agent"]

# 模型简称映射
MODEL_SHORT_NAME = {
    "gpt-4o": "gpt4o",
    "gpt-3.5-turbo": "gpt3.5",
    "gpt-4": "gpt4",
    "gpt-4-turbo": "gpt4turbo",
}

# Aggregator 可选模型
AGGREGATOR_MODELS = ["gpt-4o", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo", "gpt-4o-mini", "llama-3.1-8b-instant"]

# Presenter/Debater 可选模型列表
AVAILABLE_MODELS = [
    "Qwen/Qwen2-7B-Instruct",
    "internlm/internlm2_5-7b-chat",
    "THUDM/GLM-4-9B-0414",
    "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
]

# Debater 可选列表
DEBATER_MODELS = ["None"] + AVAILABLE_MODELS

# Combine 选项
COMBINE_OPTIONS = ["combine1", "combine2", "combine3", "combine4", "combine5", "combine6", "combine7"]

# Test 选项
TEST_OPTIONS = [1, 2, 3]

# Chain 选项
CHAIN_OPTIONS = ["chain", "nochain"]

# 结构选项：1=仅Presenter, 2=Presenter+Debater
STRUCTURE_OPTIONS = [1, 2]

# Agent 数量选项
AGENT_COUNT_OPTIONS = list(range(1, 11))

# Round（轮次）选项
ROUND_OPTIONS = [1, 2, 3, 4, 5]

# API 配置
DEFAULT_API_KEY = "sk-rpkympkltraddspakixwctwfhzgmrrplnefauiuawxcszlwr"
DEFAULT_UIUI_API_KEY = "sk-3mOE2I1R7athPqmrAeKB84Fw1GjaPVYFB74Px3rTuwxwOrwL"
DEFAULT_BACKEND = "siliconflow"

# Backend 选项
BACKEND_OPTIONS = ["siliconflow", "uiui"]

# 默认目录
DEFAULT_BENCHMARK_DIR = "rare_dataset/after_manage"
DEFAULT_QUESTION_FILE = "question_dataset/after_selection1.jsonl"
QUESTION_OUTPUT_DIR = "results/questions"

# 默认值
DEFAULT_TOKEN = 16000
DEFAULT_ROUND = 3
DEFAULT_PARALLEL = 3
