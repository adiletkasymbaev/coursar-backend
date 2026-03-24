from django.urls import path
from attendance.views import (
    AttendanceListView,
    AttendanceCreateView,
    AttendanceDetailView,
    AttendanceUpdateView,
    AttendanceDeleteView,
    AttendanceBulkCreateView,
    AttendanceStatsView
)

app_name = 'attendance'

urlpatterns = [
    # Список и создание
    path('', AttendanceListView.as_view(), name='list'),
    path('create/', AttendanceCreateView.as_view(), name='create'),
    path('bulk/', AttendanceBulkCreateView.as_view(), name='bulk-create'),
    path('stats/', AttendanceStatsView.as_view(), name='stats'),
    
    # Детальная, обновление, удаление
    path('<uuid:id>/', AttendanceDetailView.as_view(), name='detail'),
    path('<uuid:id>/update/', AttendanceUpdateView.as_view(), name='update'),
    path('<uuid:id>/delete/', AttendanceDeleteView.as_view(), name='delete'),
]
