import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from catalog.models import Course, Room
from groups.models import Group
from people.models import Mentor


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
def auth_client(api_client, user_manager):
    """Авторизованный клиент"""
    refresh = RefreshToken.for_user(user_manager)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_manager


@pytest.fixture
def course():
    """Создание курса"""
    return Course.objects.create(
        name='Python Developer',
        category='it',
        default_price=5000,
        duration_months=6
    )


@pytest.fixture
def room():
    """Создание аудитории"""
    return Room.objects.create(
        name='Room 101',
        capacity=15
    )


@pytest.fixture
def mentor():
    """Создание ментора"""
    return Mentor.objects.create(
        full_name='Алексей Менторов',
        phone='+996700654321',
        specializations=['Java', 'Spring']
    )


# ==================== COURSE TESTS ====================

@pytest.mark.django_db
class TestCourseListView:
    """Тесты для списка курсов"""

    def test_list_courses_authenticated(self, auth_client, course):
        """Получение списка курсов авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:course-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_courses_filter_by_category(self, auth_client, course):
        """Фильтрация курсов по категории"""
        client, user = auth_client
        url = reverse('catalog:course-list')
        
        response = client.get(url, {'category': 'it'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['category'] == 'it'

    def test_list_courses_filter_by_active(self, auth_client, course):
        """Фильтрация курсов по статусу активности"""
        client, user = auth_client
        url = reverse('catalog:course-list')
        
        response = client.get(url, {'is_active': True})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['is_active'] is True

    def test_list_courses_search(self, auth_client, course):
        """Поиск курсов по названию"""
        client, user = auth_client
        url = reverse('catalog:course-list')
        
        response = client.get(url, {'search': 'Python'})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_list_courses_unauthenticated(self, api_client):
        """Получение списка курсов неавторизованным пользователем"""
        url = reverse('catalog:course-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestCourseCreateView:
    """Тесты для создания курса"""

    def test_create_course_authenticated(self, auth_client):
        """Создание курса авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:course-create')
        
        data = {
            'name': 'Java Developer',
            'category': 'it',
            'default_price': 6000,
            'duration_months': 8,
            'is_active': True
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Course.objects.filter(id=response.data['id']).exists()

    def test_create_course_invalid_price(self, auth_client):
        """Создание курса с невалидной ценой"""
        client, user = auth_client
        url = reverse('catalog:course-create')
        
        data = {
            'name': 'Test Course',
            'category': 'it',
            'default_price': 0,  # Невалидно
            'duration_months': 6
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'default_price' in response.data

    def test_create_course_invalid_duration(self, auth_client):
        """Создание курса с невалидной длительностью"""
        client, user = auth_client
        url = reverse('catalog:course-create')
        
        data = {
            'name': 'Test Course',
            'category': 'it',
            'default_price': 5000,
            'duration_months': -1  # Невалидно
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_course_unauthenticated(self, api_client):
        """Создание курса неавторизованным пользователем"""
        url = reverse('catalog:course-create')
        
        data = {
            'name': 'Test Course',
            'category': 'it',
            'default_price': 5000
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestCourseDetailView:
    """Тесты для детального просмотра курса"""

    def test_get_course_detail(self, auth_client, course):
        """Получение детальной информации о курсе"""
        client, user = auth_client
        url = reverse('catalog:course-detail', kwargs={'id': course.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(course.id)
        assert 'groups_count' in response.data

    def test_get_course_not_found(self, auth_client):
        """Получение несуществующего курса"""
        client, user = auth_client
        import uuid
        url = reverse('catalog:course-detail', kwargs={'id': uuid.uuid4()})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_get_course_unauthenticated(self, api_client, course):
        """Получение курса неавторизованным пользователем"""
        url = reverse('catalog:course-detail', kwargs={'id': course.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestCourseUpdateView:
    """Тесты для обновления курса"""

    def test_update_course_authenticated(self, auth_client, course):
        """Обновление курса авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:course-update', kwargs={'id': course.id})
        
        data = {
            'name': 'Python Developer Pro',
            'default_price': 7000
        }
        
        response = client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        course.refresh_from_db()
        assert course.name == 'Python Developer Pro'
        assert course.default_price == 7000

    def test_update_course_invalid_price(self, auth_client, course):
        """Обновление курса с невалидной ценой"""
        client, user = auth_client
        url = reverse('catalog:course-update', kwargs={'id': course.id})
        
        data = {'default_price': -100}
        
        response = client.patch(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_course_unauthenticated(self, api_client, course):
        """Обновление курса неавторизованным пользователем"""
        url = reverse('catalog:course-update', kwargs={'id': course.id})
        
        data = {'name': 'New Name'}
        
        response = api_client.patch(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestCourseDeleteView:
    """Тесты для удаления курса"""

    def test_delete_course_authenticated(self, auth_client, course):
        """Удаление курса авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:course-delete', kwargs={'id': course.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Course.objects.filter(id=course.id).exists()

    def test_delete_course_with_groups(self, auth_client, course, room, mentor):
        """Попытка удаления курса с активными группами"""
        client, user = auth_client
        
        # Создаём группу для этого курса
        Group.objects.create(
            course=course,
            mentor=mentor,
            room=room,
            name='Test Group',
            max_students=12,
            started_at='2024-01-01'
        )
        
        url = reverse('catalog:course-delete', kwargs={'id': course.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить курс с активными группами' in str(response.data)

    def test_delete_course_unauthenticated(self, api_client, course):
        """Удаление курса неавторизованным пользователем"""
        url = reverse('catalog:course-delete', kwargs={'id': course.id})
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ==================== ROOM TESTS ====================

@pytest.mark.django_db
class TestRoomListView:
    """Тесты для списка аудиторий"""

    def test_list_rooms_authenticated(self, auth_client, room):
        """Получение списка аудиторий авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:room-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_rooms_filter_by_capacity(self, auth_client, room):
        """Фильтрация аудиторий по вместимости"""
        client, user = auth_client
        url = reverse('catalog:room-list')
        
        # Создаём ещё одну аудиторию
        Room.objects.create(name='Room 202', capacity=30)
        
        response = client.get(url, {'capacity_min': 20})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['capacity'] >= 20

    def test_list_rooms_search(self, auth_client, room):
        """Поиск аудиторий по названию"""
        client, user = auth_client
        url = reverse('catalog:room-list')
        
        response = client.get(url, {'search': '101'})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_list_rooms_unauthenticated(self, api_client):
        """Получение списка аудиторий неавторизованным пользователем"""
        url = reverse('catalog:room-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRoomCreateView:
    """Тесты для создания аудитории"""

    def test_create_room_authenticated(self, auth_client):
        """Создание аудитории авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:room-create')
        
        data = {
            'name': 'Room 202',
            'capacity': 25,
            'is_active': True
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Room.objects.filter(id=response.data['id']).exists()

    def test_create_room_invalid_capacity(self, auth_client):
        """Создание аудитории с невалидной вместимостью"""
        client, user = auth_client
        url = reverse('catalog:room-create')
        
        data = {
            'name': 'Room 303',
            'capacity': 0  # Невалидно
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'capacity' in response.data

    def test_create_room_capacity_too_high(self, auth_client):
        """Создание аудитории со слишком большой вместимостью"""
        client, user = auth_client
        url = reverse('catalog:room-create')
        
        data = {
            'name': 'Big Hall',
            'capacity': 150  # Больше 100
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_room_unauthenticated(self, api_client):
        """Создание аудитории неавторизованным пользователем"""
        url = reverse('catalog:room-create')
        
        data = {'name': 'Room 404', 'capacity': 20}
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRoomDetailView:
    """Тесты для детального просмотра аудитории"""

    def test_get_room_detail(self, auth_client, room):
        """Получение детальной информации об аудитории"""
        client, user = auth_client
        url = reverse('catalog:room-detail', kwargs={'id': room.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(room.id)

    def test_get_room_unauthenticated(self, api_client, room):
        """Получение аудитории неавторизованным пользователем"""
        url = reverse('catalog:room-detail', kwargs={'id': room.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRoomUpdateView:
    """Тесты для обновления аудитории"""

    def test_update_room_authenticated(self, auth_client, room):
        """Обновление аудитории авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:room-update', kwargs={'id': room.id})
        
        data = {
            'name': 'Room 101-A',
            'capacity': 20
        }
        
        response = client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        room.refresh_from_db()
        assert room.name == 'Room 101-A'

    def test_update_room_unauthenticated(self, api_client, room):
        """Обновление аудитории неавторизованным пользователем"""
        url = reverse('catalog:room-update', kwargs={'id': room.id})
        
        data = {'name': 'New Name'}
        
        response = api_client.patch(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRoomDeleteView:
    """Тесты для удаления аудитории"""

    def test_delete_room_authenticated(self, auth_client, room):
        """Удаление аудитории авторизованным пользователем"""
        client, user = auth_client
        url = reverse('catalog:room-delete', kwargs={'id': room.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Room.objects.filter(id=room.id).exists()

    def test_delete_room_with_groups(self, auth_client, room, course, mentor):
        """Попытка удаления аудитории с активными группами"""
        client, user = auth_client
        
        # Создаём группу в этой аудитории
        Group.objects.create(
            course=course,
            mentor=mentor,
            room=room,
            name='Test Group',
            max_students=12,
            started_at='2024-01-01'
        )
        
        url = reverse('catalog:room-delete', kwargs={'id': room.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить аудиторию с активными группами' in str(response.data)

    def test_delete_room_unauthenticated(self, api_client, room):
        """Удаление аудитории неавторизованным пользователем"""
        url = reverse('catalog:room-delete', kwargs={'id': room.id})
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
