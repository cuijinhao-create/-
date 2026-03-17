from django.db import models


class DefectRecord(models.Model):
    task_name = models.CharField(max_length=100, default="未命名任务", verbose_name="任务名称")
    original_file_name = models.CharField(max_length=255, default="", verbose_name="原始文件名")
    file_size = models.CharField(max_length=50, default="0 KB", verbose_name="文件大小")
    detect_type = models.CharField(max_length=20, default='图片', verbose_name="检测类型")
    status = models.CharField(max_length=20, default='成功', verbose_name="状态")  # 成功/失败

    # 路径留存 (原文件与处理后的文件)
    original_file_path = models.CharField(max_length=255, null=True, blank=True, verbose_name="原文件路径")
    image = models.CharField(max_length=255, verbose_name="处理后文件路径")

    # 检测结果核心数据
    confidence = models.FloatField(default=0.0, verbose_name="平均置信度")
    defect_count = models.IntegerField(default=0, verbose_name="缺陷数量")
    defect_label = models.CharField(max_length=100, verbose_name="缺陷类型")
    risk_level = models.CharField(max_length=50, null=True, blank=True, verbose_name="风险等级")
    advice = models.TextField(null=True, blank=True, verbose_name="处理建议")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="检测时间")

    def __str__(self):
        return f"[{self.task_name}] {self.original_file_name} - {self.status}"