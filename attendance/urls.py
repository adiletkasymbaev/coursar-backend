from django.urls import path
from attendance.views import (
    AttendanceListView,
    AttendanceCreateView,
    AttendanceDetailView,
    AttendanceUpdateView,
    AttendanceDeleteView,
    AttendanceBulkCreateView,
    AttendanceStatsView,
    MentorAttendanceListView,
    MentorAttendanceStatsView,
    MentorAttendanceCancelView,
    MentorAttendanceArchiveView,
    MentorQRTokenCreateView,
    MentorQRScanView,
    UsersWithRolesView,
    UserAttendancesView,
    TodayAttendancesView,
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

    # ==================== MENTOR ATTENDANCE ====================
    # Менеджер: список и статистика
    path('mentor-attendance/', MentorAttendanceListView.as_view(), name='mentor-attendance-list'),
    path('mentor-attendance/stats/', MentorAttendanceStatsView.as_view(), name='mentor-attendance-stats'),
    path('mentor-attendance/<uuid:id>/cancel/', MentorAttendanceCancelView.as_view(), name='mentor-attendance-cancel'),
    path('mentor-attendance/<uuid:id>/archive/', MentorAttendanceArchiveView.as_view(), name='mentor-attendance-archive'),

    # Ментор: получение QR-кода
    path('mentor-attendance/qr-token/', MentorQRTokenCreateView.as_view(), name='mentor-qr-token'),

    # Сканирование QR (с авторизацией)
    path('mentor-attendance/scan/<str:token>/', MentorQRScanView.as_view(), name='mentor-qr-scan'),

    # ==================== USERS & ATTENDANCE ====================
    # Все пользователи с ролями
    path('users/', UsersWithRolesView.as_view(), name='users-with-roles'),

    # Приходы/уходы конкретного пользователя
    path('users/<int:user_id>/attendances/', UserAttendancesView.as_view(), name='user-attendances'),

    # Посещения за сегодня
    path('today/', TodayAttendancesView.as_view(), name='today-attendances'),
]
