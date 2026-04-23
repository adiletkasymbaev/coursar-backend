from django.urls import path
from config.views import (
    ConfigurationDetailView,
    ConfigurationUpdateView,
    SchoolModeLabelsView,
)

app_name = 'config'

urlpatterns = [
    path('', ConfigurationDetailView.as_view(), name='configuration-detail'),
    path('update/', ConfigurationUpdateView.as_view(), name='configuration-update'),
    path('labels/', SchoolModeLabelsView.as_view(), name='school-mode-labels'),
]
