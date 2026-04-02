# Debate Mixture of Agent (MoA)

本仓库用于运行医疗场景下的多智能体辩论推理（MoA）与结果评测，当前已统一为命令行入口，不再依赖旧界面脚本。

## 1. 仓库结构

```text
.
├─ main.py                      # MoA 主入口（推荐）
├─ moa_launcher/                # MoA CLI 参数解析、组合生成、任务调度
├─ MoA/                         # 核心多智能体辩论与聚合逻辑
├─ reward_model.py              # 奖励模型封装（HF pipeline）
├─ accur_calculate/
│  ├─ main.py                   # 评测主入口（score / eval）
│  ├─ score_mode.py             # 分数聚合
│  ├─ eval_mode.py              # API 评测（accuracy/safety/exact/error）
│  └─ ...
└─ dataset/
   ├─ rare_dataset/
   ├─ normal_dataset/
   └─ question_dataset/
```

## 2. 环境准备

建议使用 Python 3.10+。

```bash
pip install openai backoff requests tiktoken numpy torch transformers langchain-huggingface langchain-community faiss-cpu pandas
```

说明：
- `pandas` 仅用于安全评估时读取 `safety metric.xlsx`，没有该文件时会自动使用内置规则。
- 启用奖励模型时会从 Hugging Face 加载 `sfairXC/FsfairX-LLaMA3-RM-v0.1`，请确保 `torch/transformers` 可用且机器资源足够。

## 3. 数据组织约定

### 3.1 rare 数据
- 每个病例子目录至少包含 `patient_info.json`
- 真值读取字段：`Final Name`

### 3.2 normal 数据
- 每个病例子目录保留以下 5 个文件：
  - `diagnosis.json`
  - `diagnostic_test.json`
  - `initial_information.json`
  - `medical_history.json`
  - `physical_examination.json`
- 真值默认从 `diagnosis.json` 中读取 `diagnosis.final_diagnosis`

### 3.3 question 数据
- 使用 `jsonl/json` 文件（如 `dataset/question_dataset/after_selection.jsonl`）
- 运行该模式需要 `compare_group.question_answer` 相关模块可导入

## 4. 运行 MoA（主入口）

入口：`main.py`

combine1-12是已经写好用于测试的组合预设, 具体组合方式详见preset.py

先预览组合（不执行）：

```bash
python main.py --dataset-type rare --benchmark-dir dataset/rare_dataset --preview-only --preview-lines 10
```

执行一组 rare 测试（示例）：

```bash
python main.py --dataset-type rare --benchmark-dir dataset/rare_dataset --aggregator-models gpt-4o --tokens 16000 --tests 1 --chains nochain --rounds 3 --combines combine1 --structures 1 --agent-counts 2 --parallel 3 --no-use-reward-model
```

执行 normal 测试（示例）：

```bash
python main.py --dataset-type normal --benchmark-dir dataset/normal_dataset --aggregator-models gpt-4o --combines combine1 --structures 1 --agent-counts 2
```

执行 question 测试（示例）：

```bash
python main.py --dataset-type question --question-file dataset/question_dataset/after_selection.jsonl --aggregator-models gpt-4o --combines combine1 --structures 1 --agent-counts 2
```

输出位置：
- `rare/normal`：写回各病例子目录，文件名形如 `DMoA_...json`
- `question`：写入 `results/questions/DMoA_...json`


信息分割：
combine 11,12,13 为信息分割的组合


奖励模型：
- 关闭方式：`--no-use-reward-model`。


### 6.2 eval 模式（调用模型评测）

accuracy：

```bash
python accur_calculate/main.py --mode eval --task-type accuracy --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_accuracy.json --api-key YOUR_KEY
```

exact：

```bash
python accur_calculate/main.py --mode eval --task-type exact --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_exact.json --api-key YOUR_KEY
```

safety（依赖 accuracy 结果）：

```bash
python accur_calculate/main.py --mode eval --task-type safety --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_safety.json --reference-output results/eval_accuracy.json --round-num 3 --api-key YOUR_KEY
```

error（依赖 exact 结果）：

```bash
python accur_calculate/main.py --mode eval --task-type error --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_error.json --reference-output results/eval_exact.json --api-key YOUR_KEY
```

## 7. 注意事项

- 当前代码中的默认路径（如 `rare_dataset/after_manage`、`question_dataset/after_selection1.jsonl`）与现仓库数据目录不一致，建议始终显式传参：
  - `--benchmark-dir dataset/rare_dataset` / `dataset/normal_dataset`
  - `--question-file dataset/question_dataset/after_selection.jsonl`
- 仓库中存在硬编码 API key（`moa_launcher/constants.py`、`MoA/MoA.py`），建议尽快替换为环境变量并轮换密钥。
- 若 `question` 模式报 `compare_group` 导入错误，需要补齐对应模块或调整 `PYTHONPATH`。

