from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    LoginView, TokenRefreshView, ProfileView,
    ChangeNameView, ChangePasswordView,
    LogoutView, DeleteAccountView,
    UserViewSet
)

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')

app_name = 'accounts'

urlpatterns = [
    # Аутентификация
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    
    # Профиль
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/change-name/', ChangeNameView.as_view(), name='change-name'),
    path('profile/change-password/', ChangePasswordView.as_view(), name='change-password'),
    
    # Удаление аккаунта
    path('account/delete/', DeleteAccountView.as_view(), name='delete-account'),
    
    # Users CRUD
    path('', include(router.urls)),
]
