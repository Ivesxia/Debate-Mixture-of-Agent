import os
import re
import json

def _serialize_prediction_full(pred):
    """保留预测中的完整诊断字段，供评估模型阅读。"""
    if pred is None:
        return None
    if isinstance(pred, str):
        return pred
    try:
        return json.dumps(pred, ensure_ascii=False, indent=2)
    except Exception:
        return str(pred)


def _extract_prediction_text(pred):
    """尽量提取预测中的疾病名称，便于评分"""
    if pred is None:
        return None
    if isinstance(pred, str):
        return pred
    if isinstance(pred, list) and pred:
        return _extract_prediction_text(pred[0])
    if isinstance(pred, dict):
        for key in ["diagnosis", "final_diagnosis", "diagnosis_name", "predicted_diagnosis", "name", "Final Name"]:
            if key in pred and pred[key]:
                return pred[key]
        if "diagnoses" in pred and pred["diagnoses"]:
            return _extract_prediction_text(pred["diagnoses"][0])
        if "result" in pred:
            return _extract_prediction_text(pred["result"])
        return json.dumps(pred, ensure_ascii=False)
    return str(pred)

def _load_truth(gt_path, dataset_type):
    with open(gt_path, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)

    if dataset_type == "normal":
        if isinstance(ground_truth, dict):
            if "diagnosis" in ground_truth and isinstance(ground_truth["diagnosis"], dict):
                return ground_truth["diagnosis"].get("final_diagnosis") or ground_truth["diagnosis"].get("Final Name")
            return ground_truth.get("final_diagnosis") or ground_truth.get("Final Name")
    else:  # rare 默认
        return ground_truth.get("Final Name")
    return None

def load_compare_data(gt_path, pred_path, dataset_type="rare"):
    """单模型结果加载。dataset_type: rare|normal"""
    truth_ill = _load_truth(gt_path, dataset_type)

    with open(pred_path, "r", encoding="utf-8") as f:
        prediction = json.load(f)

    if prediction is None:
        print(f"Error: {pred_path} 中的预测结果无效，跳过该文件")
        return truth_ill, None

    if dataset_type == "normal":
        # normal 评估读取完整诊断字段（如 diagnosis/rationale/evidence/uncertainty、top-N 列表）
        prediction = _serialize_prediction_full(prediction)

    return truth_ill, prediction




def load_MoA_compare_data(gt_path, pred_path, dataset_type="rare"):
    """MoA 结果加载。dataset_type: rare|normal"""
    truth_ill = _load_truth(gt_path, dataset_type)

    with open(pred_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        # 先把 result 解析成字典
        if isinstance(data.get('result'), str):
            try:
                raw_result = data['result']
                cleaned = re.sub(r"^```json\\s*|\\s*```$", "", raw_result.strip(), flags=re.MULTILINE)
                prediction = json.loads(cleaned)
            except json.JSONDecodeError:
                print(f"Error decoding JSON from {pred_path}")
                prediction = raw_result

        else:
            prediction = data.get('result')
        # print(prediction)

    if prediction is None:
        prediction = data

    if dataset_type == "normal":
        # normal 评估读取完整诊断字段（如 diagnosis/rationale/evidence/uncertainty、top-N 列表）
        prediction = _serialize_prediction_full(prediction)

    return truth_ill, prediction
