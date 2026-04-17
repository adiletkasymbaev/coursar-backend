from django.urls import path
from groups.views import (
    # Group
    GroupListView, GroupCreateView, GroupDetailView,
    GroupUpdateView, GroupDeleteView, GroupInvoiceCreateView,
    # Enrollment
    EnrollmentListView, EnrollmentCreateView, EnrollmentDetailView,
    EnrollmentUpdateView, EnrollmentExitView, EnrollmentFreezeView,
    EnrollmentTransferView, EnrollmentFinancialStatsView,
    # Schedule
    ScheduleListView, ScheduleCreateView, ScheduleDetailView,
    ScheduleUpdateView, ScheduleDeleteView, GroupScheduleView,
    # Statistics
    StatisticsGeneralView, StatisticsStudentsView, StatisticsGroupsView,
    StatisticsMentorsView
)

app_name = 'groups'

urlpatterns = [
    # Groups
    path('groups/', GroupListView.as_view(), name='group-list'),
    path('groups/create/', GroupCreateView.as_view(), name='group-create'),
    path('groups/<uuid:id>/', GroupDetailView.as_view(), name='group-detail'),
    path('groups/<uuid:id>/update/', GroupUpdateView.as_view(), name='group-update'),
    path('groups/<uuid:id>/delete/', GroupDeleteView.as_view(), name='group-delete'),
    path('groups/<uuid:id>/create-invoices/', GroupInvoiceCreateView.as_view(), name='group-create-invoices'),

    # Enrollments
    path('enrollments/', EnrollmentListView.as_view(), name='enrollment-list'),
    path('enrollments/create/', EnrollmentCreateView.as_view(), name='enrollment-create'),
    path('enrollments/<uuid:id>/', EnrollmentDetailView.as_view(), name='enrollment-detail'),
    path('enrollments/<uuid:id>/update/', EnrollmentUpdateView.as_view(), name='enrollment-update'),
    path('enrollments/<uuid:id>/exit/', EnrollmentExitView.as_view(), name='enrollment-exit'),
    path('enrollments/<uuid:id>/freeze/', EnrollmentFreezeView.as_view(), name='enrollment-freeze'),
    path('enrollments/<uuid:id>/transfer/', EnrollmentTransferView.as_view(), name='enrollment-transfer'),
    path('enrollments/<uuid:id>/financial-stats/', EnrollmentFinancialStatsView.as_view(), name='enrollment-financial-stats'),

    # Schedules
    path('schedules/', ScheduleListView.as_view(), name='schedule-list'),
    path('schedules/create/', ScheduleCreateView.as_view(), name='schedule-create'),
    path('schedules/<uuid:id>/', ScheduleDetailView.as_view(), name='schedule-detail'),
    path('schedules/<uuid:id>/update/', ScheduleUpdateView.as_view(), name='schedule-update'),
    path('schedules/<uuid:id>/delete/', ScheduleDeleteView.as_view(), name='schedule-delete'),
    path('groups/<uuid:group_id>/schedules/', GroupScheduleView.as_view(), name='group-schedule'),

    # Statistics
    path('statistics/general/', StatisticsGeneralView.as_view(), name='statistics-general'),
    path('statistics/students/', StatisticsStudentsView.as_view(), name='statistics-students'),
    path('statistics/groups/', StatisticsGroupsView.as_view(), name='statistics-groups'),
    path('statistics/mentors/', StatisticsMentorsView.as_view(), name='statistics-mentors'),
]
