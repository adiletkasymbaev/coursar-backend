from django.urls import path
from catalog.views import (
    CourseListView, CourseCreateView, CourseDetailView,
    CourseUpdateView, CourseDeleteView,
    RoomListView, RoomCreateView, RoomDetailView,
    RoomUpdateView, RoomDeleteView
)

app_name = 'catalog'

urlpatterns = [
    # Courses
    path('courses/', CourseListView.as_view(), name='course-list'),
    path('courses/create/', CourseCreateView.as_view(), name='course-create'),
    path('courses/<uuid:id>/', CourseDetailView.as_view(), name='course-detail'),
    path('courses/<uuid:id>/update/', CourseUpdateView.as_view(), name='course-update'),
    path('courses/<uuid:id>/delete/', CourseDeleteView.as_view(), name='course-delete'),
    
    # Rooms
    path('rooms/', RoomListView.as_view(), name='room-list'),
    path('rooms/create/', RoomCreateView.as_view(), name='room-create'),
    path('rooms/<uuid:id>/', RoomDetailView.as_view(), name='room-detail'),
    path('rooms/<uuid:id>/update/', RoomUpdateView.as_view(), name='room-update'),
    path('rooms/<uuid:id>/delete/', RoomDeleteView.as_view(), name='room-delete'),
]
