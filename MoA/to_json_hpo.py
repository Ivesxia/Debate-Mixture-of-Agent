import json
import os
import requests
import tiktoken
from openai import OpenAI, RateLimitError
from MoA.utils.LLM_utils import extract_usage_summary

ALIBABA_MAX_OUTPUT_TOKENS = 8192


def count_tokens(text, model="gpt-4o-mini"):
    try:
        enc = tiktoken.encoding_for_model(model)
    except:
        enc = tiktoken.get_encoding("cl100k_base")  # 通用模型
    return len(enc.encode(text))


def to_json_hpo(api_key,base_url,patient_info,model_name,max_total_tokens, return_metadata=False, backend=None):
    client = OpenAI(api_key=api_key, base_url=base_url)

    prompt='''
You are an advanced medical diagnostic robot trained on extensive real-world clinical data. Your task is to perform a comprehensive differential diagnosis by analyzing all provided patient information, including symptoms, medical history, physical findings, and diagnostic test results. Carefully evaluate the clinical relevance of each finding, identify underlying pathophysiological mechanisms, and integrate all available evidence to determine the most plausible conditions explaining the presentation. Correlate patterns across systems, prioritize diagnoses based on likelihood and clinical coherence, and exclude less consistent possibilities through reasoning. Your response must be written entirely in English and formatted as **strictly valid JSON**. Include **exactly three** diagnoses, no more and no less, ranked by probability. For each diagnosis, provide the following fields: `"name"` — the precise disease or condition name, and `"evidence"` — a concise, evidence-based justification summarizing the key findings that support the diagnosis.'''
    
    input_text = prompt + "\n" + patient_info
    input_tokens = count_tokens(input_text, model=model_name)
    max_output_tokens = max_total_tokens - input_tokens
    usage_backend = backend
    if not usage_backend:
        base_url_text = (base_url or "").lower()
        if "siliconflow" in base_url_text:
            usage_backend = "siliconflow"
        elif "uiuiapi.com" in base_url_text:
            usage_backend = "uiui"
        elif "dashscope.aliyuncs.com" in base_url_text:
            usage_backend = "alibaba"
        else:
            usage_backend = "openai"
    if usage_backend == "alibaba":
        max_output_tokens = min(max_output_tokens, ALIBABA_MAX_OUTPUT_TOKENS)
    if max_output_tokens <= 0:
        raise ValueError("The input patient_info is too long and exceeds the token limit. to_json_hpo failed.")
    if isinstance(patient_info, dict):
        patient_info = json.dumps(patient_info)
    
    output=None
    usage_summary = None

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=model_name,
                max_tokens=max_output_tokens,
                messages=[
                    {"role": "user", "content": prompt},
                    {"role": "user", "content": patient_info}
                ]
            )
            output = response.choices[0].message.content
            usage_summary = extract_usage_summary(
                response=response,
                model_name=model_name,
                backend=usage_backend,
                agent_name="single_chain",
            )
            break
        except Exception as e:
            print(f"The {attempt+1} attempt failed: {e}")

    if return_metadata:
        return {
            "output": output,
            "usage_summary": usage_summary,
        }

    return output
