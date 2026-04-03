# Debate Mixture of Agent (MoA)

本仓库用于医疗场景下的多智能体辩论推理（MoA）与结果评测，当前统一为命令行运行。

## 1. 仓库结构

```text
.
├─ main.py                      # MoA 主入口
├─ moa_launcher/                # MoA CLI 参数解析、组合生成、任务调度
├─ MoA/                         # 核心辩论与聚合逻辑
├─ reward_model.py              # 奖励模型封装（HF pipeline）
├─ accur_calculate/
│  ├─ main.py                   # 评测主入口（仅两种模式：exact_accuracy / safety）
│  ├─ eval_mode.py              # 底层评测执行（accuracy/safety/exact/error）
│  ├─ score_mode.py             # 旧分数聚合模块（保留）
│  └─ safety_eval/
└─ dataset/
   ├─ rare_dataset/
   ├─ normal_dataset/
   └─ question_dataset/
```

## 2. 环境准备

建议 Python 3.10+。

```bash
pip install openai backoff requests tiktoken numpy torch transformers langchain-huggingface langchain-community faiss-cpu pandas
```

说明：
- 开启奖励模型时会加载 `sfairXC/FsfairX-LLaMA3-RM-v0.1`，请确保 `torch/transformers` 可用。
- `pandas` 仅用于安全评估读取 `safety metric.xlsx`；无该文件时会回退内置规则。

## 3. 数据组织

### 3.1 rare
- 每个病例子目录至少有 `patient_info.json`
- 真值默认字段：`Final Name`

### 3.2 normal
- 每个病例子目录保留：
  - `diagnosis.json`
  - `diagnostic_test.json`
  - `initial_information.json`
  - `medical_history.json`
  - `physical_examination.json`
- 真值默认字段：`diagnosis.final_diagnosis`

### 3.3 question
- 输入为 `jsonl/json`（如 `dataset/question_dataset/after_selection.jsonl`）
- 该模式依赖 `compare_group.question_answer` 模块

## 4. 运行 MoA

入口：`main.py`

预览参数组合（不执行）：

```bash
python main.py --dataset-type rare --benchmark-dir dataset/rare_dataset --preview-only --preview-lines 10
```

执行一组 rare 示例：

```bash
python main.py --dataset-type rare --benchmark-dir dataset/rare_dataset --aggregator-models gpt-4o --tokens 16000 --tests 1 --chains nochain --rounds 3 --combines combine1 --structures 1 --agent-counts 2 --parallel 3 --no-use-reward-model
```

normal 示例：

```bash
python main.py --dataset-type normal --benchmark-dir dataset/normal_dataset --aggregator-models gpt-4o --combines combine1 --structures 1 --agent-counts 2
```

question 示例：

```bash
python main.py --dataset-type question --question-file dataset/question_dataset/after_selection.jsonl --aggregator-models gpt-4o --combines combine1 --structures 1 --agent-counts 2
```

补充：
- 奖励模型开关：`--use-reward-model` / `--no-use-reward-model`
- 组合预设在 `moa_launcher/presets.py`（当前包含 `combine1~combine10`）

输出位置：
- `rare/normal`：写回病例目录，文件名 `DMoA_*.json`
- `question`：写入 `results/questions/DMoA_*.json`

### 4.1 GUI（中英文可切换）

启动 GUI（默认英文）：

```bash
python run_GUI.py --lang en
```

启动 GUI（默认中文）：

```bash
python run_GUI.py --lang zh
```

运行后可在面板顶部通过 `Language: English / 中文` 实时切换界面语言。

## 5. 运行评测（accur_calculate）

入口：`accur_calculate/main.py`

当前主程序只保留两个模式。

### 5.1 模式一：exact_accuracy

流程：自动执行 `exact -> error`，最后合并为一个输出文件。

```bash
python accur_calculate/main.py --mode exact_accuracy --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_exact_accuracy.json --api-key YOUR_KEY
```

输出说明：
- 最终只保留 `--output-file` 指定的合并结果
- 中间临时文件会自动删除

### 5.2 模式二：safety

流程：自动执行 `accuracy -> safety`，最终只输出 safety 结果。

```bash
python accur_calculate/main.py --mode safety --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_safety.json --round-num 3 --api-key YOUR_KEY
```

输出说明：
- 仅保留 safety 结果文件
- 中间 accuracy 临时文件自动删除

## 6. 常见参数

- `--compare-type {moa,single}`：预测文件解析方式
- `--dataset-type {rare,normal}`：数据集类型
- `--allow-normal-fallback`：normal 文件名从 `_normal_` 回退到旧命名
- `--skip-moa-meta-check`：跳过 `use_aggregator/debate_rounds/prompt_profile` 一致性检查
- `--parallel`：评测并行线程数

## 7. 注意事项

- 当前代码中的默认路径（如 `rare_dataset/after_manage`、`question_dataset/after_selection1.jsonl`）与本仓库 `dataset/*` 目录不一致，建议总是显式传参。
- 仓库中存在硬编码 API key（`moa_launcher/constants.py`、`MoA/MoA.py`），建议改为环境变量并轮换密钥。
- 若 question 模式报 `compare_group` 导入错误，需要补齐对应模块或调整 `PYTHONPATH`。
