import os
import uuid
import cv2
import shutil
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from .models import DefectRecord
from .core_logic import map_8_to_38, analyze_wafer_defect
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

# ================= 1. 图片检测接口 =================
class DefectDetectView(APIView):
    def post(self, request, *args, **kwargs):
        task_name = request.POST.get('task_name', '未命名图片检测')
        image_file = request.FILES.get('image')

        if not image_file:
            return Response({'error': '没有收到图片'}, status=400)

        original_filename = image_file.name
        file_size_kb = f"{round(image_file.size / 1024, 2)} KB"

        # 📁 1. 确保专属的图片文件夹存在
        img_input_dir = os.path.join(settings.MEDIA_ROOT, 'images', 'input')
        img_output_dir = os.path.join(settings.MEDIA_ROOT, 'images', 'output')
        os.makedirs(img_input_dir, exist_ok=True)
        os.makedirs(img_output_dir, exist_ok=True)

        # 生成原图和处理图的文件名
        orig_filename = f"orig_{uuid.uuid4().hex[:8]}.jpg"
        proc_filename = f"proc_{uuid.uuid4().hex[:8]}.jpg"

        # 拼接完整的绝对路径
        orig_filepath = os.path.join(img_input_dir, orig_filename)
        proc_filepath = os.path.join(img_output_dir, proc_filename)

        # 2. 保存原图到 input 文件夹
        with open(orig_filepath, 'wb+') as dest:
            for chunk in image_file.chunks():
                dest.write(chunk)

        # 3. 复制一份到 output 文件夹给YOLO画框用
        shutil.copy(orig_filepath, proc_filepath)

        from ultralytics import YOLO
        model = YOLO(r"E:\python\WaferDefectSystem\models\best.pt")

        results = model(proc_filepath)
        annotated_img = results[0].plot()
        cv2.imwrite(proc_filepath, annotated_img)  # 覆盖写入画框后的图

        # 🧠 解析检测结果
        label_name = map_8_to_38(results)
        d_count = len(results[0].boxes) if len(results[0].boxes) > 0 else 0

        avg_conf = 0.0
        if d_count > 0:
            avg_conf = sum([float(box.conf) for box in results[0].boxes]) / d_count

        diagnosis = analyze_wafer_defect(label_name, avg_conf)

        # 🌟 存入数据库 (注意这里的路径变了，加上了 images/input 和 images/output)
        DefectRecord.objects.create(
            task_name=task_name,
            original_file_name=original_filename,
            file_size=file_size_kb,
            detect_type='图片',
            status='成功',
            original_file_path=f"images/input/{orig_filename}",
            image=f"images/output/{proc_filename}",
            confidence=round(avg_conf, 4),
            defect_count=d_count,
            defect_label=label_name,
            risk_level=diagnosis['risk_level'],
            advice=diagnosis['advice']
        )

        return Response({
            'label': label_name,
            'image_url': request.build_absolute_uri(settings.MEDIA_URL + f"images/output/{proc_filename}"),
            'risk_level': diagnosis['risk_level'],
            'advice': diagnosis['advice']
        })

# ================= 2. 视频检测接口 =================
class VideoDetectView(APIView):
    def post(self, request, *args, **kwargs):
        task_name = request.POST.get('task_name', '未命名视频检测')
        video_file = request.FILES.get('video')

        if not video_file:
            return Response({'error': '没有收到视频文件'}, status=400)

        original_filename = video_file.name
        file_size_mb = f"{round(video_file.size / 1024 / 1024, 2)} MB"

        input_dir = os.path.join(settings.MEDIA_ROOT, 'videos', 'input')
        output_dir = os.path.join(settings.MEDIA_ROOT, 'videos', 'output')
        os.makedirs(input_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)

        input_filename = f"orig_vid_{uuid.uuid4().hex[:6]}.mp4"
        input_path = os.path.join(input_dir, input_filename)

        # 保存原视频
        with open(input_path, 'wb+') as dest:
            for chunk in video_file.chunks():
                dest.write(chunk)

        output_filename = f"proc_vid_{uuid.uuid4().hex[:6]}.mp4"
        output_path = os.path.join(output_dir, output_filename)

        cap = cv2.VideoCapture(input_path)
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        if fps == 0: fps = 24
        fourcc = cv2.VideoWriter_fourcc(*'avc1')
        out = cv2.VideoWriter(output_path, fourcc, fps, (int(cap.get(3)), int(cap.get(4))))

        from ultralytics import YOLO
        model = YOLO(r"E:\python\WaferDefectSystem\models\best.pt")

        unique_labels = set()
        max_defect_in_frame = 0
        total_conf = 0.0
        conf_count = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret: break
            results = model(frame)
            boxes = results[0].boxes

            if len(boxes) > 0:
                max_defect_in_frame = max(max_defect_in_frame, len(boxes))
                for box in boxes:
                    unique_labels.add(results[0].names[int(box.cls)])
                    total_conf += float(box.conf)
                    conf_count += 1

            out.write(results[0].plot())

        cap.release()
        out.release()

        # 🧠 汇总分析
        avg_conf = (total_conf / conf_count) if conf_count > 0 else 0.0
        label_mapping = {
            'center': 'Center', 'edge-loc': 'Edge-Loc', 'loc': 'Loc', 'locs': 'Locs',
            'edge-ring': 'Edge-Ring', 'scratch': 'Scratch', 'random': 'Random', 'donut': 'Donut', 'normal': 'Normal'
        }
        final_labels = 'Normal' if not unique_labels else ', '.join(
            [label_mapping.get(l.lower(), l) for l in unique_labels])
        diagnosis = analyze_wafer_defect(final_labels, avg_conf)

        # 🌟 写入数据库
        DefectRecord.objects.create(
            task_name=task_name,
            original_file_name=original_filename,
            file_size=file_size_mb,
            detect_type='视频',
            status='成功',
            original_file_path='videos/input/' + input_filename,
            image='videos/output/' + output_filename,
            confidence=round(avg_conf, 4),
            defect_count=max_defect_in_frame,
            defect_label=final_labels,
            risk_level=diagnosis['risk_level'],
            advice=diagnosis['advice']
        )

        return Response({
            'video_url': request.build_absolute_uri(settings.MEDIA_URL + 'videos/output/' + output_filename),
            'label': final_labels,
            'risk_level': diagnosis['risk_level'],
            'advice': diagnosis['advice']
        })


# ================= 3. 数据统计接口 =================
class StatisticsView(APIView):
    def get(self, request, *args, **kwargs):
        label_counts = DefectRecord.objects.exclude(defect_label='Normal').values('defect_label').annotate(
            count=Count('id'))
        pie_data = [{'value': item['count'], 'name': item['defect_label']} for item in label_counts]

        daily_counts = DefectRecord.objects.annotate(date=TruncDate('created_at')).values('date').annotate(
            count=Count('id')).order_by('date')
        dates = [item['date'].strftime('%Y-%m-%d') for item in daily_counts if item['date']]
        counts = [item['count'] for item in daily_counts if item['date']]

        return Response(
            {'total_count': sum(counts), 'pie_data': pie_data, 'line_data': {'dates': dates, 'counts': counts}})


# ================= 4. 历史记录接口 (支持搜索 & 全量字段返回) =================
class HistoryView(APIView):
    def get(self, request, *args, **kwargs):
        search_query = request.GET.get('search', '')
        records = DefectRecord.objects.all().order_by('-created_at')

        if search_query:
            records = records.filter(
                Q(task_name__icontains=search_query) | Q(original_file_name__icontains=search_query))

        data = [{
            'id': r.id,
            'task_name': r.task_name,
            'original_file_name': r.original_file_name,
            'file_size': r.file_size,
            'detect_type': r.detect_type,
            'status': r.status,
            'confidence': r.confidence,
            'defect_count': r.defect_count,
            'orig_url': request.build_absolute_uri(
                settings.MEDIA_URL + r.original_file_path) if r.original_file_path else '',
            'res_url': request.build_absolute_uri(settings.MEDIA_URL + r.image) if r.image else '',
            'defect_label': r.defect_label,
            'risk_level': r.risk_level,
            'advice': r.advice,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
        } for r in records]

        return Response({'history': data})


# ================= 5. 删除记录接口 =================
# 👇 终极杀招：强制让 Django 全局中间件对这个类的所有请求放行！
@method_decorator(csrf_exempt, name='dispatch')
class RecordDeleteView(APIView):

    def delete(self, request, pk, *args, **kwargs):
        try:
            record = DefectRecord.objects.get(pk=pk)

            # 🧹 顺手把硬盘里的原文件和处理后的文件也物理删除，节省空间
            if record.original_file_path:
                orig_path = os.path.join(settings.MEDIA_ROOT, record.original_file_path.replace('/', '\\'))
                if os.path.exists(orig_path):
                    os.remove(orig_path)
            if record.image:
                res_path = os.path.join(settings.MEDIA_ROOT, record.image.replace('/', '\\'))
                if os.path.exists(res_path):
                    os.remove(res_path)

            record.delete()  # 删除数据库记录
            return Response({'message': '记录和文件均已成功删除'})
        except DefectRecord.DoesNotExist:
            return Response({'error': '记录不存在'}, status=404)