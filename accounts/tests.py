import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.fixture
def api_client():
    """Фикстура для API клиента"""
    return APIClient()


@pytest.fixture
def user_manager():
    """Создание пользователя с ролью менеджера"""
    return User.objects.create_user(
        username='manager_test',
        password='testpass123',
        email='manager@test.com',
        first_name='Иван',
        last_name='Менеджеров',
        role='manager'
    )


@pytest.fixture
def user_mentor():
    """Создание пользователя с ролью ментора"""
    user = User.objects.create_user(
        username='mentor_test',
        password='testpass123',
        email='mentor@test.com',
        first_name='Петр',
        last_name='Менторов',
        role='mentor'
    )
    # Создаём профиль ментора и связываем с пользователем
    from people.models import Mentor
    mentor = Mentor.objects.create(
        full_name='Петр Менторов',
        phone='+996700123456',
        specializations=['Python', 'Django']
    )
    # Связываем через User.mentor_profile
    user.mentor_profile = mentor
    user.save()
    return user


@pytest.fixture
def user_director():
    """Создание пользователя с ролью директора"""
    return User.objects.create_user(
        username='director_test',
        password='testpass123',
        email='director@test.com',
        first_name='Директор',
        last_name='Директоров',
        role='director'
    )


@pytest.fixture
def auth_client(api_client, user_manager):
    """Авторизованный клиент"""
    refresh = RefreshToken.for_user(user_manager)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_manager


@pytest.mark.django_db
class TestLoginView:
    """Тесты для эндпоинта логина"""

    def test_login_success(self, api_client, user_manager):
        """Успешный вход"""
        url = reverse('accounts:login')
        response = api_client.post(url, {
            'username': 'manager_test',
            'password': 'testpass123'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert 'user' in response.data
        assert response.data['user']['username'] == 'manager_test'

    def test_login_invalid_credentials(self, api_client):
        """Неверные учётные данные"""
        url = reverse('accounts:login')
        response = api_client.post(url, {
            'username': 'nonexistent',
            'password': 'wrongpass'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_inactive_user(self, api_client):
        """Вход неактивного пользователя"""
        User.objects.create_user(
            username='inactive_user',
            password='testpass123',
            is_active=False
        )
        url = reverse('accounts:login')
        response = api_client.post(url, {
            'username': 'inactive_user',
            'password': 'testpass123'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestTokenRefreshView:
    """Тесты для обновления токена"""

    def test_token_refresh_success(self, api_client, user_manager):
        """Успешное обновление токена"""
        # Получаем refresh токен
        refresh = RefreshToken.for_user(user_manager)
        
        url = reverse('accounts:token-refresh')
        response = api_client.post(url, {'refresh': str(refresh)})
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data

    def test_token_refresh_invalid(self, api_client):
        """Невалидный refresh токен"""
        url = reverse('accounts:token-refresh')
        response = api_client.post(url, {'refresh': 'invalid_token'})
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestProfileView:
    """Тесты для просмотра профиля"""

    def test_get_profile_authenticated(self, auth_client):
        """Получение профиля авторизованным пользователем"""
        client, user = auth_client
        url = reverse('accounts:profile')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == user.username
        assert response.data['email'] == user.email
        assert response.data['role'] == user.role

    def test_get_profile_unauthenticated(self, api_client):
        """Получение профиля неавторизованным пользователем"""
        url = reverse('accounts:profile')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_profile_mentor(self, api_client, user_mentor):
        """Получение профиля ментора с mentor_profile"""
        refresh = RefreshToken.for_user(user_mentor)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        url = reverse('accounts:profile')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['mentor_profile'] is not None
        assert 'specializations' in response.data['mentor_profile']


@pytest.mark.django_db
class TestChangeNameView:
    """Тесты для изменения имени"""

    def test_change_name_success(self, auth_client):
        """Успешное изменение имени"""
        client, user = auth_client
        url = reverse('accounts:change-name')
        
        response = client.put(url, {
            'first_name': 'НовоеИмя',
            'last_name': 'НоваяФамилия',
            'middle_name': 'Отчество'
        })
        
        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.first_name == 'НовоеИмя'
        assert user.last_name == 'НоваяФамилия'

    def test_change_name_missing_fields(self, auth_client):
        """Изменение имени с отсутствующими полями"""
        client, user = auth_client
        url = reverse('accounts:change-name')
        
        response = client.put(url, {
            'first_name': 'НовоеИмя'
            # last_name отсутствует
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_name_unauthenticated(self, api_client):
        """Изменение имени неавторизованным пользователем"""
        url = reverse('accounts:change-name')
        response = api_client.put(url, {
            'first_name': 'НовоеИмя',
            'last_name': 'НоваяФамилия'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestChangePasswordView:
    """Тесты для изменения пароля"""

    def test_change_password_success(self, auth_client):
        """Успешное изменение пароля"""
        client, user = auth_client
        url = reverse('accounts:change-password')
        
        response = client.put(url, {
            'current_password': 'testpass123',
            'new_password': 'newpass456!@#'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['detail'] == 'Пароль успешно изменён'
        
        # Проверяем, что новый пароль работает
        user.refresh_from_db()
        assert user.check_password('newpass456!@#')

    def test_change_password_wrong_current(self, auth_client):
        """Изменение пароля с неверным текущим паролем"""
        client, user = auth_client
        url = reverse('accounts:change-password')
        
        response = client.put(url, {
            'current_password': 'wrongpass',
            'new_password': 'newpass456!@#'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_weak_new(self, auth_client):
        """Изменение пароля на слабый новый пароль"""
        client, user = auth_client
        url = reverse('accounts:change-password')
        
        response = client.put(url, {
            'current_password': 'testpass123',
            'new_password': '123'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_unauthenticated(self, api_client):
        """Изменение пароля неавторизованным пользователем"""
        url = reverse('accounts:change-password')
        response = api_client.put(url, {
            'current_password': 'testpass123',
            'new_password': 'newpass456!@#'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestLogoutView:
    """Тесты для выхода из системы"""

    def test_logout_success(self, auth_client):
        """Успешный выход"""
        client, user = auth_client
        refresh = RefreshToken.for_user(user)
        
        url = reverse('accounts:logout')
        response = client.post(url, {'refresh': str(refresh)})
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['detail'] == 'Вы успешно вышли из системы'

    def test_logout_invalid_token(self, auth_client):
        """Выход с невалидным токеном"""
        client, user = auth_client
        
        url = reverse('accounts:logout')
        response = client.post(url, {'refresh': 'invalid_token'})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_logout_unauthenticated(self, api_client):
        """Выход неавторизованным пользователем"""
        url = reverse('accounts:logout')
        response = api_client.post(url, {'refresh': 'some_token'})
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestDeleteAccountView:
    """Тесты для удаления аккаунта"""

    def test_delete_account_success(self, api_client, user_director):
        """Успешное удаление аккаунта (когда есть другие пользователи)"""
        # Создаём второго пользователя
        User.objects.create_user(
            username='second_user',
            password='testpass123',
            role='manager'
        )
        
        refresh = RefreshToken.for_user(user_director)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        url = reverse('accounts:delete-account')
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not User.objects.filter(id=user_director.id).exists()

    def test_delete_only_active_user(self, api_client):
        """Попытка удалить единственный активный аккаунт"""
        # Создаём только одного пользователя
        user = User.objects.create_user(
            username='only_user',
            password='testpass123',
            role='manager'
        )
        
        refresh = RefreshToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        url = reverse('accounts:delete-account')
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить единственный активный аккаунт' in response.data['detail']

    def test_delete_account_unauthenticated(self, api_client):
        """Удаление аккаунта неавторизованным пользователем"""
        url = reverse('accounts:delete-account')
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestUserPermissions:
    """Тесты прав доступа для разных ролей"""

    def test_manager_access(self, api_client, user_manager):
        """Проверка доступа менеджера ко всем эндпоинтам"""
        refresh = RefreshToken.for_user(user_manager)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        # Профиль
        response = api_client.get(reverse('accounts:profile'))
        assert response.status_code == status.HTTP_200_OK
        
        # Изменение имени
        response = api_client.put(reverse('accounts:change-name'), {
            'first_name': 'Test',
            'last_name': 'Test'
        })
        assert response.status_code == status.HTTP_200_OK

    def test_mentor_access(self, api_client, user_mentor):
        """Проверка доступа ментора ко всем эндпоинтам"""
        refresh = RefreshToken.for_user(user_mentor)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        # Профиль
        response = api_client.get(reverse('accounts:profile'))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['role'] == 'mentor'

    def test_director_access(self, api_client, user_director):
        """Проверка доступа директора ко всем эндпоинтам"""
        refresh = RefreshToken.for_user(user_director)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        # Профиль
        response = api_client.get(reverse('accounts:profile'))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['role'] == 'director'
