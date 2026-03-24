from django.urls import path
from audit.views import ActionLogListView, ActionLogDetailView

app_name = 'audit'

urlpatterns = [
    path('logs/', ActionLogListView.as_view(), name='log-list'),
    path('logs/<uuid:id>/', ActionLogDetailView.as_view(), name='log-detail'),
]
