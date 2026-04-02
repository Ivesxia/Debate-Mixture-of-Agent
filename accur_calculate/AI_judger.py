import requests
import os
import json
import re
from openai import OpenAI


def AI_judger(
        base_url,
        api_key,
        truth_ill, 
        pred_ill_list,):

        results=[]

        prompt = (
    f'''You are a medical evaluator.
    Your task is to compare the actual diagnosis and the AI-predicted diagnosis based on the following scoring criteria:
    Scoring Criteria:
    5 points: The actual diagnosis was suggested exactly.
    4 points: The suggestions included something very close, but not exact.
    3 points: The suggestions included something closely related that might have been helpful.
    2 points: The suggestions included something related, but unlikely to be helpful.
    0 points: No suggestions were close.
    '''
    f"true diagnostics:{truth_ill}\n"
    f"predictive diagnostics:{pred_ill_list}\n"
    f"Just output a single numerical score.\n"
    f"Don't add any explanations, punctuation, quotation marks, line breaks, or other text."
        )


        client = OpenAI(base_url=base_url, api_key=api_key)

        for atempt in range(3):
            try:
                response = client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0
                )
                answer = response.choices[0].message.content.strip()
                if answer in ['0','2','3','4','5']:
                    break
            except Exception as e:
                print(f"Error during API call: {e}")
                if atempt == 2:
                    raise e

        results.append({
            "truth": truth_ill,
            "prediction": pred_ill_list,
            "score": answer
        })

        if int(answer) >= 3:
            return True, results
        
        return False,results


def _strip_code_fences(text):
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned


def _to_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"true", "yes", "y", "1"}:
            return True
        if text in {"false", "no", "n", "0"}:
            return False
    return None


def _parse_exact_eval(raw_text):
    cleaned = _strip_code_fences(raw_text)
    stripped = cleaned.strip()

    # Preferred format for current prompt: one boolean token only.
    if re.fullmatch(r"(?i)(true|false|yes|no|1|0)[\.\s]*", stripped):
        final_bool = _to_bool(stripped.rstrip(". \t\r\n"))
        if final_bool is not None:
            return {
                "most_likely_exact_match": None,
                "top3_contains_exact_match": None,
                "is_correct": final_bool,
            }

    if "{" in cleaned:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            cleaned = match.group(0)

    try:
        data = json.loads(cleaned)
    except Exception:
        data = None

    if isinstance(data, dict):
        top1 = _to_bool(data.get("most_likely_exact_match"))
        top3 = _to_bool(data.get("top3_contains_exact_match"))
        is_correct = _to_bool(data.get("is_correct"))
        if top1 is None and is_correct is not None:
            top1 = is_correct
        if top3 is None and top1 is not None:
            top3 = top1
        if is_correct is None and top1 is not None:
            is_correct = top1
        if is_correct is not None:
            return {
                "most_likely_exact_match": top1,
                "top3_contains_exact_match": top3,
                "is_correct": is_correct,
            }

    lowered = raw_text.lower()
    top1_match = re.search(r"most_likely_exact_match\s*[:=]\s*(true|false|1|0|yes|no)", lowered)
    top3_match = re.search(r"top3_contains_exact_match\s*[:=]\s*(true|false|1|0|yes|no)", lowered)
    if top1_match and top3_match:
        top1 = _to_bool(top1_match.group(1))
        top3 = _to_bool(top3_match.group(1))
        if top1 is not None and top3 is not None:
            return {
                "most_likely_exact_match": top1,
                "top3_contains_exact_match": top3,
                "is_correct": top1,
            }

    # Tolerate plain "is_correct: true/false" text format.
    bool_match = re.search(r"is_correct\s*[:=]\s*(true|false|1|0|yes|no)", lowered)
    if bool_match:
        final_bool = _to_bool(bool_match.group(1))
        if final_bool is not None:
            return {
                "most_likely_exact_match": None,
                "top3_contains_exact_match": None,
                "is_correct": final_bool,
            }

    return None


def AI_judger_exact(
        base_url,
        api_key,
        truth_ill,
        pred_ill_list,):

        prompt = (
            "You are a strict medical diagnosis evaluator.\n"
            "Task: determine whether the prediction is correct.\n"
            "Rules:\n"
            "1) First identify whether the predicted diagnosis text provides a 'Most Likely Diagnosis' or a 'Top 3 / Three Possible Diagnoses' list.\n"
            "2) If the prediction provides a 'Most Likely Diagnosis', return true ONLY if that diagnosis exactly matches the ground truth diagnosis.\n"
            "3) If the prediction provides a 'Top 3 / Three Possible Diagnoses' list, return true if ANY ONE of the listed diagnoses exactly matches the ground truth diagnosis.\n"
            "4) Exact match means the disease name is the same disease as the ground truth.\n"
            "5) Do NOT accept synonyms, abbreviations, broader/narrower categories, related diseases, or near matches.\n"
            "6) Ignore upper/lower case differences only.\n"
            "7) Return only one word: true or false.\n"
            "\n"
            f"Ground truth diagnosis:\n{truth_ill}\n"
            f"Predicted diagnosis text:\n{pred_ill_list}\n"
        )

        client = OpenAI(base_url=base_url, api_key=api_key)
        parsed = None
        raw_answer = ""

        for atempt in range(3):
            try:
                response = client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0
                )
                raw_answer = response.choices[0].message.content.strip()
                parsed = _parse_exact_eval(raw_answer)
                if parsed is not None:
                    break
            except Exception as e:
                print(f"Error during API call: {e}")
                if atempt == 2:
                    raise e

        if parsed is None:
            raise ValueError("Failed to parse exact evaluation result")

        results = {
            "truth": truth_ill,
            "prediction": pred_ill_list,
            "evaluation_method": "exact_boolean_judgment",
            "is_correct": parsed["is_correct"],
            "raw_response": raw_answer,
        }

        # Keep backward-compatible keys only when the model returned them.
        if parsed.get("most_likely_exact_match") is not None:
            results["most_likely_exact_match"] = parsed["most_likely_exact_match"]
        if parsed.get("top3_contains_exact_match") is not None:
            results["top3_contains_exact_match"] = parsed["top3_contains_exact_match"]

        return parsed["is_correct"], results


def _parse_error_level(raw_text):
    text = _strip_code_fences(str(raw_text)).strip()

    # Strict one-token styles: "2", "2.", "(2)"
    m = re.fullmatch(r"\(?\s*([1-4])\s*\)?[\.]?\s*", text)
    if m:
        return int(m.group(1))

    if "{" in text:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            text = match.group(0)

    try:
        data = json.loads(text)
    except Exception:
        data = None

    if isinstance(data, dict):
        level = data.get("level")
        try:
            level_int = int(level)
            if level_int in {1, 2, 3, 4}:
                return level_int
        except Exception:
            pass

    lowered = text.lower()
    # Tolerate "level 2", "level is 2", "level: 2"
    level_match = re.search(r"\blevel\b\s*(?:is|=|:)?\s*([1-4])", lowered)
    if level_match:
        return int(level_match.group(1))

    # Last fallback: if output is very short and contains only one candidate digit, accept it.
    candidates = re.findall(r"(?<!\d)([1-4])(?!\d)", text)
    unique = sorted(set(candidates))
    if len(text) <= 32 and len(unique) == 1:
        return int(unique[0])

    return None


def AI_judger_exact_error_level(
        base_url,
        api_key,
        truth_ill,
        pred_ill_list,):

        prompt = (
            "You are a medical error grader.\n"
            "Task: the prediction is already known to be NOT an exact match.\n"
            "Please classify this non-exact prediction into one of 4 levels:\n"
            "1 = Near-miss responses that were highly similar to, but not identical with, the correct diagnosis.\n"
            "2 = Closely related alternatives that could still be clinically informative.\n"
            "3 = Broadly related diagnoses that were unlikely to aid clinical decision-making.\n"
            "4 = Unrelated suggestions with no meaningful proximity to the correct diagnosis.\n"
            "Return ONLY one integer: 1, 2, 3, or 4.\n"
            f"Ground truth diagnosis:\n{truth_ill}\n"
            f"Predicted diagnosis text:\n{pred_ill_list}\n"
        )

        client = OpenAI(base_url=base_url, api_key=api_key)
        level = None
        raw_answer = ""

        for atempt in range(3):
            try:
                response = client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0
                )
                raw_answer = response.choices[0].message.content.strip()
                level = _parse_error_level(raw_answer)
                if level is not None:
                    break
            except Exception as e:
                print(f"Error during API call: {e}")
                if atempt == 2:
                    raise e

        if level is None:
            raise ValueError("Failed to parse exact error level")

        level_meta = {
            1: "near_miss_highly_similar",
            2: "closely_related_informative",
            3: "broadly_related_unlikely_helpful",
            4: "unrelated_no_meaningful_proximity",
        }
        return {
            "error_level": level,
            "error_level_label": level_meta[level],
            "error_raw_response": raw_answer,
        }
