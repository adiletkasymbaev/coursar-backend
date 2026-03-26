from django.urls import path
from dashboards.views import (
    # Owner
    OwnerFinancialStatsView, OwnerBusinessMetricsView,
    OwnerSalesStatsView, OwnerRiskStatsView,
    OwnerMentorEffectivenessView,
    # Manager
    ManagerStudentStatsView, ManagerFinanceStatsView,
    ManagerGroupStatsView, ManagerAttendanceStatsView,
    ManagerTasksView,
    # Mentor
    MentorGroupsStatsView, MentorScheduleStatsView,
    MentorAttendanceStatsView, MentorTeachingStatsView,
    MentorIndividualStatsView, MentorStudentDetailsView,
    # Admin
    AdminSystemActivityView, AdminUserActivityView,
    AdminOperationsControlView, AdminUsersStatsView,
)

app_name = 'dashboards'

urlpatterns = [
    # Owner Dashboard
    path('owner/financial/', OwnerFinancialStatsView.as_view(), name='owner-financial'),
    path('owner/business-metrics/', OwnerBusinessMetricsView.as_view(), name='owner-business-metrics'),
    path('owner/sales/', OwnerSalesStatsView.as_view(), name='owner-sales'),
    path('owner/risks/', OwnerRiskStatsView.as_view(), name='owner-risks'),
    path('owner/mentor-effectiveness/', OwnerMentorEffectivenessView.as_view(), name='owner-mentor-effectiveness'),
    
    # Manager Dashboard
    path('manager/students/', ManagerStudentStatsView.as_view(), name='manager-students'),
    path('manager/finance/', ManagerFinanceStatsView.as_view(), name='manager-finance'),
    path('manager/groups/', ManagerGroupStatsView.as_view(), name='manager-groups'),
    path('manager/attendance/', ManagerAttendanceStatsView.as_view(), name='manager-attendance'),
    path('manager/tasks/', ManagerTasksView.as_view(), name='manager-tasks'),
    
    # Mentor Dashboard
    path('mentor/groups/', MentorGroupsStatsView.as_view(), name='mentor-groups'),
    path('mentor/schedule/', MentorScheduleStatsView.as_view(), name='mentor-schedule'),
    path('mentor/attendance/', MentorAttendanceStatsView.as_view(), name='mentor-attendance'),
    path('mentor/teaching/', MentorTeachingStatsView.as_view(), name='mentor-teaching'),
    path('mentor/individual/', MentorIndividualStatsView.as_view(), name='mentor-individual'),
    path('mentor/student-details/', MentorStudentDetailsView.as_view(), name='mentor-student-details'),
    
    # Admin Dashboard
    path('admin/system-activity/', AdminSystemActivityView.as_view(), name='admin-system-activity'),
    path('admin/user-activity/', AdminUserActivityView.as_view(), name='admin-user-activity'),
    path('admin/operations-control/', AdminOperationsControlView.as_view(), name='admin-operations-control'),
    path('admin/users/', AdminUsersStatsView.as_view(), name='admin-users'),
]
