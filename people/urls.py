from django.urls import path
from people.views import (
    StudentListView, StudentCreateView, StudentDetailView,
    StudentUpdateView, StudentDeleteView, StudentFinancialStatsView,
    MentorListView, MentorCreateView, MentorDetailView,
    MentorUpdateView, MentorDeleteView, MentorCredentialsView,
    StudentCredentialsView
)

app_name = 'people'

urlpatterns = [
    # Students
    path('students/', StudentListView.as_view(), name='student-list'),
    path('students/create/', StudentCreateView.as_view(), name='student-create'),
    path('students/<uuid:id>/', StudentDetailView.as_view(), name='student-detail'),
    path('students/<uuid:id>/update/', StudentUpdateView.as_view(), name='student-update'),
    path('students/<uuid:id>/delete/', StudentDeleteView.as_view(), name='student-delete'),
    path('students/<uuid:id>/financial-stats/', StudentFinancialStatsView.as_view(), name='student-financial-stats'),
    path('students/<uuid:id>/credentials/', StudentCredentialsView.as_view(), name='student-credentials'),

    # Mentors
    path('mentors/', MentorListView.as_view(), name='mentor-list'),
    path('mentors/create/', MentorCreateView.as_view(), name='mentor-create'),
    path('mentors/<uuid:id>/', MentorDetailView.as_view(), name='mentor-detail'),
    path('mentors/<uuid:id>/update/', MentorUpdateView.as_view(), name='mentor-update'),
    path('mentors/<uuid:id>/delete/', MentorDeleteView.as_view(), name='mentor-delete'),
    path('mentors/<uuid:id>/credentials/', MentorCredentialsView.as_view(), name='mentor-credentials'),
]
