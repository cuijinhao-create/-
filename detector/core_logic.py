def map_8_to_38(results):
    """
    解析 YOLO 推理结果，提取出图中【所有】不同的缺陷标签，并用逗号拼接。
    """
    # 1. 如果没有检测到任何缺陷框，直接返回正常
    if not results or len(results[0].boxes) == 0:
        return 'Normal'

    label_mapping = {
        'center': 'Center',
        'edge-loc': 'Edge-Loc',
        'loc': 'Loc',
        'locs': 'Locs',
        'edge-ring': 'Edge-Ring',
        'scratch': 'Scratch',
        'random': 'Random',
        'donut': 'Donut',
        'normal': 'Normal'
    }

    # 2. 使用集合 (set) 来保存缺陷，这样可以自动去重
    # 比如图里有 3个Loc 和 1个Scratch，我们只要知道有 Loc 和 Scratch 就行
    detected_labels = set()

    for box in results[0].boxes:
        class_id = int(box.cls)
        raw_label = results[0].names[class_id]
        final_label = label_mapping.get(raw_label.lower(), raw_label)
        detected_labels.add(final_label)

    # 3. 如果没抓到有效标签，返回正常
    if not detected_labels:
        return 'Normal'

    # 4. 把多个标签用逗号拼起来，变成 "Edge-Ring, Scratch" 这种格式
    return ', '.join(list(detected_labels))


def analyze_wafer_defect(label_name, confidence):
    """
    晶圆缺陷专家诊断系统 (支持多缺陷综合研判)
    """
    if label_name == 'Normal':
        return {
            'risk_level': 'Low',
            'advice': '晶圆表面正常，无明显缺陷，可安全进入下一道工序。'
        }

    # 把 "Edge-Ring, Scratch" 拆开，变成列表 ['edge-ring', 'scratch']
    labels = [l.strip().lower() for l in label_name.split(',')]

    highest_risk = 'Low'
    all_advice = []

    # 遍历图里的每一种缺陷，给出针对性建议，并评估最高风险
    for label in labels:
        risk = 'Low'
        advice = ''

        if label in ['scratch']:
            risk = 'High'
            advice = '[Scratch 划痕] 请立即停止生产线！检查机械臂或晶圆传输轨道是否有物理摩擦，建议直接隔离该批次晶圆。'

        elif label in ['center', 'donut']:
            risk = 'High'
            advice = '[中心/环状缺陷] 大概率是旋涂工艺中转速不均、或喷嘴局部堵塞导致，请紧急检查刻蚀或涂胶机台的状态参数。'

        elif label in ['edge-loc', 'edge-ring']:
            risk = 'Medium'
            advice = '[边缘缺陷] 可能与腔室边缘漏气、受热不均或固定夹具磨损有关，建议抽检并校准边缘参数。'

        elif label in ['loc', 'locs', 'random']:
            risk = 'Medium'
            advice = '[局部/颗粒缺陷] 多由环境颗粒物 (Particle) 掉落引起，请立即检查洁净室风机滤网及运行状况。'

        else:
            risk = 'Medium'
            advice = f'[{label} 异常] 建议由人工介入进行复检确认。'

        all_advice.append(advice)

        # 🌟 风险升级逻辑：只要包含一个高危缺陷，整体就是高危
        if risk == 'High':
            highest_risk = 'High'
        elif risk == 'Medium' and highest_risk != 'High':
            highest_risk = 'Medium'

    # 把多条建议拼接在一起
    final_advice = ' | '.join(all_advice)

    return {
        'risk_level': highest_risk,
        'advice': final_advice
    }