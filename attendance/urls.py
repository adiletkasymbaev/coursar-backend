from django.urls import path
from attendance.views import (
    AttendanceListView,
    AttendanceCreateView,
    AttendanceDetailView,
    AttendanceUpdateView,
    AttendanceDeleteView,
    AttendanceBulkCreateView,
    AttendanceStatsView,
    AttendanceJournalView,
    LessonListView,
    LessonCreateView,
    LessonAutoGenerateView,
    LessonDetailView,
    LessonUpdateView,
    LessonDeleteView,
    LessonAttendanceBulkView,
    LessonRescheduleView,
    LessonCancelView,
    LessonSubstituteView,
    LessonStatsView,
    AttendanceExtendedStatsView,
    MentorAttendanceListView,
    MentorAttendanceStatsView,
    MentorAttendanceSummaryStatsView,
    MentorAttendanceCancelView,
    MentorAttendanceArchiveView,
    MentorQRTokenCreateView,
    MentorQRScanView,
    UsersWithRolesView,
    UserAttendancesView,
    TodayAttendancesView,
    MentorMyAttendanceView,
    StudentMyEnrollmentsView,
    StudentMyAttendanceView,
    StudentMyAttendanceStatsView,
    StudentMyPaymentsView,
    StudentMyScheduleTodayView,
)

app_name = 'attendance'

urlpatterns = [
    # Список и создание
    path('', AttendanceListView.as_view(), name='list'),
    path('create/', AttendanceCreateView.as_view(), name='create'),
    path('bulk/', AttendanceBulkCreateView.as_view(), name='bulk-create'),
    path('stats/', AttendanceStatsView.as_view(), name='stats'),

    # Lessons
    path('lessons/', LessonListView.as_view(), name='lesson-list'),
    path('lessons/create/', LessonCreateView.as_view(), name='lesson-create'),
    path('lessons/auto-generate/', LessonAutoGenerateView.as_view(), name='lesson-auto-generate'),
    path('lessons/<uuid:id>/', LessonDetailView.as_view(), name='lesson-detail'),
    path('lessons/<uuid:id>/update/', LessonUpdateView.as_view(), name='lesson-update'),
    path('lessons/<uuid:id>/delete/', LessonDeleteView.as_view(), name='lesson-delete'),
    path('lessons/<uuid:id>/attendance/', LessonAttendanceBulkView.as_view(), name='lesson-attendance-bulk'),
    path('lessons/<uuid:id>/reschedule/', LessonRescheduleView.as_view(), name='lesson-reschedule'),
    path('lessons/<uuid:id>/cancel/', LessonCancelView.as_view(), name='lesson-cancel'),
    path('lessons/<uuid:id>/substitute/', LessonSubstituteView.as_view(), name='lesson-substitute'),
    path('lessons/stats/', LessonStatsView.as_view(), name='lesson-stats'),

    # Extended stats
    path('extended-stats/', AttendanceExtendedStatsView.as_view(), name='extended-stats'),
    path('journal/', AttendanceJournalView.as_view(), name='journal'),

    # Детальная, обновление, удаление
    path('<uuid:id>/', AttendanceDetailView.as_view(), name='detail'),
    path('<uuid:id>/update/', AttendanceUpdateView.as_view(), name='update'),
    path('<uuid:id>/delete/', AttendanceDeleteView.as_view(), name='delete'),

    # ==================== MENTOR ATTENDANCE ====================
    # Менеджер: список и статистика
    path('mentor-attendance/', MentorAttendanceListView.as_view(), name='mentor-attendance-list'),
    path('mentor-attendance/stats/', MentorAttendanceStatsView.as_view(), name='mentor-attendance-stats'),
    path('mentor-attendance/summary-stats/', MentorAttendanceSummaryStatsView.as_view(), name='mentor-attendance-summary-stats'),
    path('mentor-attendance/<uuid:id>/cancel/', MentorAttendanceCancelView.as_view(), name='mentor-attendance-cancel'),
    path('mentor-attendance/<uuid:id>/archive/', MentorAttendanceArchiveView.as_view(), name='mentor-attendance-archive'),

    # Ментор: мои посещения
    path('mentor-attendance/my/', MentorMyAttendanceView.as_view(), name='mentor-my-attendance'),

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

    # ==================== STUDENT API ====================
    path('student/my-enrollments/', StudentMyEnrollmentsView.as_view(), name='student-my-enrollments'),
    path('student/my-attendance/', StudentMyAttendanceView.as_view(), name='student-my-attendance'),
    path('student/my-attendance-stats/', StudentMyAttendanceStatsView.as_view(), name='student-my-attendance-stats'),
    path('student/my-payments/', StudentMyPaymentsView.as_view(), name='student-my-payments'),
    path('student/my-schedule-today/', StudentMyScheduleTodayView.as_view(), name='student-schedule-today'),
]
