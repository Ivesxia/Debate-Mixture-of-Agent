import json
import os
from to_json_hpo import to_json_hpo

api_key = "sk-i9kLDp3SuH3xnNWEJkIeXvh8yx5F5XqZnakRQCrNr4MaIQu9"
base_url = "https://sg.uiuiapi.com/v1"


with open("rare_dataset/after_manage/patient1/patient_info.json", 'r', encoding='utf-8') as f:
    total_patient_info = json.load(f)
    patient_info = total_patient_info['Follow-up Presentation']
    if isinstance(patient_info, str):
        patient_info_dict = json.loads(patient_info)
    else:
        patient_info_dict = patient_info

answer = to_json_hpo(api_key, base_url, patient_info_dict)
print(answer)