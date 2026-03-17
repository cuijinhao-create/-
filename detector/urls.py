from django.urls import path
from .views import (
    DefectDetectView,
    VideoDetectView,
    StatisticsView,
    HistoryView,
    RecordDeleteView
)

urlpatterns = [
    # 👇 这里全都不需要写 'api/' 前缀了！
    path('detect/', DefectDetectView.as_view(), name='detect'),
    path('detect-video/', VideoDetectView.as_view(), name='detect_video'),
    path('statistics/', StatisticsView.as_view(), name='statistics'),

    # 获取历史记录列表
    path('history/', HistoryView.as_view(), name='history'),

    # 删除单条历史记录 (注意这个 <int:pk> 必须带斜杠)
    path('history/<int:pk>/', RecordDeleteView.as_view(), name='delete_history'),
]