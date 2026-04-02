from .constants import AGENT_TYPES, AVAILABLE_MODELS

QWEN_25_32B = "Qwen/Qwen2.5-32B-Instruct"
QWEN_25_72B = "Qwen/Qwen2.5-72B-Instruct"
GLM_4_9B = "THUDM/GLM-4-9B-0414"

# 预设配置列表
PRESET_CONFIGS = {
    # ========== combine1 配置 ==========
    ("combine1", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['internlm/internlm2_5-7b-chat', 'Qwen/Qwen2-7B-Instruct'],
        "debaters": None
    },
    ("combine1", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'internlm/internlm2_5-7b-chat',
            'Qwen/Qwen2-7B-Instruct',
            'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B'
        ],
        "debaters": None
    },
    ("combine1", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['Qwen/Qwen2-7B-Instruct', 'internlm/internlm2_5-7b-chat'],
        "debaters": ['THUDM/GLM-4-9B-0414', 'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B']
    },
    ("combine1", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'Qwen/Qwen2-7B-Instruct',
            'internlm/internlm2_5-7b-chat',
            'THUDM/GLM-4-9B-0414'
        ],
        "debaters": [
            'THUDM/GLM-4-9B-0414',
            'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B',
            'internlm/internlm2_5-7b-chat'
        ]
    },
    ("combine1", 1, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'Qwen/Qwen2-7B-Instruct',
            'internlm/internlm2_5-7b-chat',
            'THUDM/GLM-4-9B-0414',
            'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B'
        ],
        "debaters": None
    },
    # ========== combine2 配置 ==========
    ("combine2", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['deepseek-ai/DeepSeek-R1-0528-Qwen3-8B', 'THUDM/GLM-4-9B-0414'],
        "debaters": None
    },
    ("combine2", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B',
            'THUDM/GLM-4-9B-0414',
            'internlm/internlm2_5-7b-chat'
        ],
        "debaters": None
    },
    ("combine2", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['deepseek-ai/DeepSeek-R1-0528-Qwen3-8B', 'THUDM/GLM-4-9B-0414'],
        "debaters": ['internlm/internlm2_5-7b-chat', 'Qwen/Qwen2-7B-Instruct']
    },
    ("combine2", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B',
            'THUDM/GLM-4-9B-0414',
            'THUDM/GLM-4-9B-0414'
        ],
        "debaters": [
            'internlm/internlm2_5-7b-chat',
            'Qwen/Qwen2-7B-Instruct',
            'deepseek-ai/DeepSeek-R1-0528-Qwen3-8B'
        ]
    },
    # ========== combine3 配置 ==========
    ("combine3", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['minimax-m2', 'deepseek-r1'],
        "debaters": None
    },
    ("combine3", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'minimax-m2',
            'deepseek-r1',
            'gemini-2.0-flash'
        ],
        "debaters": None
    },
    ("combine3", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['minimax-m2', 'deepseek-r1'],
        "debaters": ['gemini-2.0-flash', 'kimi-k2-0905-preview']
    },
    ("combine3", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'minimax-m2',
            'deepseek-r1',
            'gemini-2.0-flash'
        ],
        "debaters": [
            'gemini-2.0-flash',
            'kimi-k2-0905-preview',
            'minimax-m2'
        ]
    },
    ("combine3", 1, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'minimax-m2',
            'deepseek-r1',
            'gemini-2.0-flash',
            'kimi-k2-0905-preview'
        ],
        "debaters": None
    },
    # ========== combine4 配置 ==========
    ("combine4", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gemini-2.0-flash', 'kimi-k2-0905-preview'],
        "debaters": None
    },
    ("combine4", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gemini-2.0-flash',
            'kimi-k2-0905-preview',
            'minimax-m2'
        ],
        "debaters": None
    },
    ("combine4", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gemini-2.0-flash', 'kimi-k2-0905-preview'],
        "debaters": ['minimax-m2', 'deepseek-r1']
    },
    ("combine4", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gemini-2.0-flash',
            'kimi-k2-0905-preview',
            'minimax-m2'
        ],
        "debaters": [
            'minimax-m2',
            'deepseek-r1',
            'gemini-2.0-flash'
        ]
    },
        # ========== combine5 配置 ==========
    ("combine5", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gpt-3.5-turbo', 'gpt-3.5-turbo'],
        "debaters": None
    },
    ("combine5", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ],
        "debaters": None
    },
    ("combine5", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gpt-3.5-turbo', 'gpt-3.5-turbo'],
        "debaters": ['gpt-3.5-turbo', 'gpt-3.5-turbo']
    },
    ("combine5", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ],
        "debaters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ]
    },
    ("combine5", 1, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ],
        "debaters": None
    },
    ("combine5", 2, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ],
        "debaters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ]
    },
    ("combine5", 2, 5): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ],
        "debaters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ]
    },
            # ========== combine6 配置 ==========
    ("combine6", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gpt-4o', 'gpt-4o'],
        "debaters": None
    },
    ("combine6", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": None
    },
    ("combine6", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gpt-4o', 'gpt-4o'],
        "debaters": ['gpt-4o', 'gpt-4o']
    },
    ("combine6", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ]
    },
    ("combine6", 1, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": None
    },
    ("combine6", 1, 5): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": None
    },
    ("combine6", 2, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ]
    },
    ("combine6", 2, 5): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ]
    },
    # ========== combine7 配置 ==========
    ("combine7", 1, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gpt-4o-mini', 'gpt-4o-mini'],
        "debaters": None
    },
    ("combine7", 1, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": None
    },
    ("combine7", 2, 2): {
        "agent_types": ["All_info_agent", "All_info_agent"],
        "presenters": ['gpt-4o-mini', 'gpt-4o-mini'],
        "debaters": ['gpt-4o-mini', 'gpt-4o-mini']
    },
    ("combine7", 2, 3): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ]
    },
    ("combine7", 1, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": None
    },
    ("combine7", 2, 4): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ]
    },
    ("combine7", 1, 5): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": None
    },
    ("combine7", 2, 5): {
        "agent_types": ["All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent", "All_info_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ]
    },

    ("combine11", 1, 3): {
        "agent_types": ["Basic_agent", "Clinical_agent", "Test_agent"],
        "presenters": [
            'gpt-4o',
            'gpt-4o',
            'gpt-4o'
        ],
        "debaters": None
    },

    ("combine12", 1, 3): {
        "agent_types": ["Basic_agent", "Clinical_agent", "Test_agent"],
        "presenters": [
            'gpt-4o-mini',
            'gpt-4o-mini',
            'gpt-4o-mini'
        ],
        "debaters": None
    },

    ("combine13", 1, 3): {
        "agent_types": ["Basic_agent", "Clinical_agent", "Test_agent"],
        "presenters": [
            'gpt-3.5-turbo',
            'gpt-3.5-turbo',
            'gpt-3.5-turbo'
        ],
        "debaters": None
    },
}




# ========== combine8 配置 ==========
# 全模型固定为 Qwen2.5-32B-Instruct（覆盖 structure=1/2, agent_count=1..10）
for structure in (1, 2):
    for agent_count in range(1, 11):
        PRESET_CONFIGS[("combine8", structure, agent_count)] = {
            "agent_types": ["All_info_agent"] * agent_count,
            "presenters": [QWEN_25_32B] * agent_count,
            "debaters": ([QWEN_25_32B] * agent_count) if structure == 2 else None,
        }

# ========== combine9 配置 ==========
# 全模型固定为 Qwen2.5-72B-Instruct（覆盖 structure=1/2, agent_count=1..10）
for structure in (1, 2):
    for agent_count in range(1, 11):
        PRESET_CONFIGS[("combine9", structure, agent_count)] = {
            "agent_types": ["All_info_agent"] * agent_count,
            "presenters": [QWEN_25_72B] * agent_count,
            "debaters": ([QWEN_25_72B] * agent_count) if structure == 2 else None,
        }

# ========== combine10 配置 ==========
# 全模型固定为 THUDM/GLM-4-9B-0414（覆盖 structure=1/2, agent_count=1..10）
for structure in (1, 2):
    for agent_count in range(1, 11):
        PRESET_CONFIGS[("combine10", structure, agent_count)] = {
            "agent_types": ["All_info_agent"] * agent_count,
            "presenters": [GLM_4_9B] * agent_count,
            "debaters": ([GLM_4_9B] * agent_count) if structure == 2 else None,
        }

# ========== 补齐 agent_count=1 预设 ==========
# combine1~combine7 早期只手写了 2/3/4/5 等配置，这里统一补 1。
for combine in ("combine1", "combine2", "combine3", "combine4", "combine5", "combine6", "combine7"):
    for structure in (1, 2):
        key_one = (combine, structure, 1)
        if key_one in PRESET_CONFIGS:
            continue

        key_two = (combine, structure, 2)
        src = PRESET_CONFIGS.get(key_two, {})

        agent_types = src.get("agent_types") or ["All_info_agent"]
        presenters = src.get("presenters") or [AVAILABLE_MODELS[0]]

        if structure == 2:
            src_debaters = src.get("debaters") or [presenters[0]]
            debaters = src_debaters[:1]
        else:
            debaters = None

        PRESET_CONFIGS[key_one] = {
            "agent_types": agent_types[:1],
            "presenters": presenters[:1],
            "debaters": debaters,
        }


def get_preset_config(combine: str, structure: int, agent_count: int) -> tuple:
    """
    获取预设配置，如果没有精确匹配则生成默认配置
    
    Args:
        combine: combine选项
        structure: 结构选项 (1 或 2)
        agent_count: Agent数量
    
    Returns:
        tuple: (配置字典, 是否为预设配置)
    """
    key = (combine, structure, agent_count)
    
    if key in PRESET_CONFIGS:
        return PRESET_CONFIGS[key], True
    
    # 生成默认配置
    agent_types = []
    presenters = []
    debaters = [] if structure == 2 else None
    
    for i in range(agent_count):
        agent_types.append(AGENT_TYPES[i % len(AGENT_TYPES)])
        presenters.append(AVAILABLE_MODELS[i % len(AVAILABLE_MODELS)])
        if structure == 2:
            debaters.append(AVAILABLE_MODELS[(i + 1) % len(AVAILABLE_MODELS)])
    
    return {
        "agent_types": agent_types,
        "presenters": presenters,
        "debaters": debaters
    }, False
