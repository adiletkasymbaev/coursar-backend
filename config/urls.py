from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls', namespace='accounts')),
    path('api/attendance/', include('attendance.urls', namespace='attendance')),
    path('api/catalog/', include('catalog.urls', namespace='catalog')),
    path('api/config/', include('config.api_urls', namespace='config')),
    path('api/finance/', include('finance.urls', namespace='finance')),
    path('api/groups/', include('groups.urls', namespace='groups')),
    path('api/people/', include('people.urls', namespace='people')),
    path('api/audit/', include('audit.urls', namespace='audit')),
    path('api/statistics/', include('dashboards.urls', namespace='dashboards')),

    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
