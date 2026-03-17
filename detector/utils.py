import os
from ultralytics import YOLO

# 加载你刚才放进来的模型
MODEL_PATH = os.path.join('models', 'best.pt')
model = YOLO(MODEL_PATH)


def process_wafer_detection(image_path):
    # 1. 模型推理
    results = model(image_path)

    # 2. 提取类别
    names = model.names
    detected_indices = results[0].boxes.cls.cpu().numpy().astype(int)

    # 3. 去重逻辑 (核心需求：不重复、不遗漏)
    detected_classes = set([names[i] for i in detected_indices])

    # 4. 判定最终标签
    if not detected_classes:
        return "Normal", results[0].plot()

    # 按字母排序并用 + 拼接 (例如: Center+Scratch)
    final_label = "+".join(sorted(list(detected_classes)))

    return final_label, results[0].plot()