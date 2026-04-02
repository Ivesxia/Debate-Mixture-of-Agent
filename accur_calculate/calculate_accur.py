import json
import os

# folder_path = 'results/single_agent/three_diogn'
# for file_name in os.listdir(folder_path):
file_path = "results\\three_diogn\\MoA_1_2_debater\\MoA_1_2_debater_combine4_gpt3.5_16000_result_3_diogn(test1)(69).json"

with open(file_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

total_cases = len(data)
total_score = 0
correct_cases = 0  # 记录分数≥3的病例数量

data= data[:total_cases]

for case in data:
    # 每个病例取最高分
    max_score = max(int(item.get("score", 0)) for item in case)
    total_score += max_score
    if max_score >= 3:
        correct_cases += 1

if total_cases > 0:
    avg_score = total_score / total_cases
    accuracy = correct_cases / total_cases * 100

    print(file_path)
    print(total_cases)
    print(f"平均分: {avg_score:.2f}")
    print(f"正确率(分数≥3): {accuracy:.2f}%")
else:
    print("没有病例数据")
