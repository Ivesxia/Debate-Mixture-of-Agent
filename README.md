# Debate-Mixture-of-Agent
![alt text](Figure1.png)

## Project Structure

```text
.
├─ main.py                      # CLI entrypoint (dmoa_launcher)
├─ run_GUI.py                   # GUI entrypoint (dmoa_runner)
├─ reward_model.py    
├─ DMoA/                
├─ dmoa_launcher/        
├─ dmoa_runner/                
├─ dmoa_shared/                 
├─ accur_calculate/             # Evaluation pipeline (exact_accuracy / safety)
├─ dataset/
│  ├─ rare_dataset/
│  ├─ normal_dataset/
│  └─ question_dataset/
└─ DMoA_GUI.spec                # PyInstaller build spec
```

## Environment Setup

Recommended Python: `3.9+`.

```bash
pip install openai backoff requests tiktoken numpy torch transformers pandas
```

Optional:
- Build `exe`: `pip install pyinstaller`
- Reward model uses `sfairXC/FsfairX-LLaMA3-RM-v0.1` and depends on `torch/transformers`.

Set API key via environment variable:


## Quick Start

### 1) GUI

Use the GUI directly:

```text
python run_GUI.py
```

GUI parameter semantics:
- `diagnosis_count`: number of diagnoses (`1` = most likely diagnosis, `3` = three possible diagnoses)
- `round_num`: interact rounds (default `2`)
- `Reward Model`: disabled by default; when enabled, output filename includes `_rm`
- `Structure`: selectable as `5*2 / 4*2 / 3*2 / 2*2 / 5*1 / 4*1 / 3*1 / 2*1` (multi-select in combination mode)


### 2) CLI

Preview combinations only:

```bash
python main.py --dataset-type rare --benchmark-dir dataset/rare_dataset --preview-only --preview-lines 10
```

Run a rare-dataset example:

```bash
python main.py --dataset-type rare --benchmark-dir dataset/rare_dataset --aggregator-models gpt-4o-mini --tokens 16000 --tests 1 --chains nochain --rounds 1 --debate-round-num 2 --combines combine7 --structures 1 --agent-counts 2 --parallel 3 --no-use-reward-model
```

CLI compatibility notes:
- `--rounds` is still used in legacy naming/parameter flow (recommended values: `1` or `3` to align with diagnosis count).
- `--debate-round-num` controls interact rounds.

## Dataset Formats

### rare_dataset

Each patient folder must contain:
- `patient_info.json`

Default ground-truth field:
- `Final Name`

### normal_dataset

Each patient folder must contain:
- `diagnosis.json`
- `diagnostic_test.json`
- `initial_information.json`
- `medical_history.json`
- `physical_examination.json`

Default ground-truth field:
- `diagnosis.final_diagnosis` (compatible fallback: `Final Name`)

### question_dataset

Supported input formats:
- `.jsonl`
- `.json`

Default file:
- `dataset/question_dataset/after_selection.jsonl`

## Output Filename Format

Default GUI (`dmoa_runner`) examples:

```text
DMoA_1_2_combine7_nochain_gpt4omini_16000_diag1_r2(test1).json
DMoA_1_2_combine7_nochain_gpt4omini_16000_diag1_r2_rm(test1).json
```

Meaning:
- `diag1/diag3`: `diagnosis_count`
- `r2`: `round_num`
- `_rm`: reward model enabled

Output locations:
- rare / normal: written back into each patient folder
- question: `results/questions/`

## Backend and API Settings

Available backends (GUI/CLI):
- `openai`
- `uiui`
- `siliconflow`
- `alibaba`
- `custom`

Notes:
- `custom` requires both `api_base_url` and `api_key`.
- Other backends can also override `api_base_url`.
- Aggregator and all agents share the same backend / api_key / api_base_url.

## Reward Model Behavior

Current behavior:
- Disabled by default
- Enabled mode initializes `sfairXC/FsfairX-LLaMA3-RM-v0.1`
- In-process cache avoids repeated model initialization per task
- Reward scoring is only used when debater exists (`structure=2`)
- If reward model initialization fails, the task raises an error directly (no silent fallback)

## Evaluation (`accur_calculate`)

Entrypoint:

```bash
python accur_calculate/main.py --help
```

### Mode 1: `exact_accuracy`


```bash
python accur_calculate/main.py --mode exact_accuracy --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_exact_accuracy.json --api-key YOUR_KEY
```

### Mode 2: `safety`


```bash
python accur_calculate/main.py --mode safety --compare-type moa --dataset-type rare --data-path dataset/rare_dataset --pred-filename DMoA_xxx.json --output-file results/eval_safety.json --round-num 3 --api-key YOUR_KEY
```

Common flags:
- `--allow-normal-fallback`: allow filename fallback from `_normal_` to legacy naming in normal dataset
- `--skip-moa-meta-check`: skip MoA metadata consistency checks
- `--parallel`: evaluation thread count
- Runtime prompt: `accur_calculate/main.py` asks for `API base URL` at startup; press Enter to keep `--base-url` (default `https://api.openai.com/v1`)


## Troubleshooting

### 1) Reward model errors

Common causes:
- Incomplete `torch/transformers` environment
- First-time HF model download failure
- Insufficient machine resources

Recommendation: verify the main workflow with reward disabled, then debug reward environment separately.

## Question
The code is currently under review and update. If you have any questions, please contact us or submit a comment.
