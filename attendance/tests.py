import pytest
from datetime import date, timedelta
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room
from groups.models import Group, Enrollment
from attendance.models import Attendance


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
    from people.models import Mentor
    mentor = Mentor.objects.create(
        full_name='Петр Менторов',
        phone='+996700123456',
        specializations=['Python', 'Django']
    )
    user.mentor_profile = mentor
    user.save()
    return user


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


@pytest.fixture
def group(course, mentor, room):
    """Создание группы"""
    return Group.objects.create(
        course=course,
        mentor=mentor,
        room=room,
        name='Python Group 1',
        max_students=12,
        schedule=[{'day': 'monday', 'time': '18:00'}, {'day': 'wednesday', 'time': '18:00'}],
        started_at=date.today()
    )


@pytest.fixture
def student(user_manager):
    """Создание студента"""
    return Student.objects.create(
        last_name='Иванов',
        first_name='Иван',
        phone='+996555123456',
        birth_date=date(2000, 5, 15),
        created_by=user_manager
    )


@pytest.fixture
def enrollment(student, group, user_manager):
    """Создание зачисления"""
    return Enrollment.objects.create(
        student=student,
        group=group,
        status=Enrollment.Status.ACTIVE,
        enrolled_at=date.today(),
        created_by=user_manager
    )


@pytest.fixture
def auth_client(api_client, user_manager):
    """Авторизованный клиент"""
    refresh = RefreshToken.for_user(user_manager)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_manager


@pytest.fixture
def attendance_record(student, group, enrollment, user_manager):
    """Создание записи посещаемости"""
    return Attendance.objects.create(
        enrollment=enrollment,
        student=student,
        group=group,
        lesson_date=date.today(),
        status=Attendance.Status.PRESENT,
        note='Хорошо работал',
        marked_by=user_manager
    )


@pytest.mark.django_db
class TestAttendanceListView:
    """Тесты для списка посещаемости"""

    def test_list_attendance_authenticated(self, auth_client, attendance_record):
        """Получение списка посещаемости авторизованным пользователем"""
        client, user = auth_client
        url = reverse('attendance:list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_attendance_filter_by_student(self, auth_client, attendance_record, student):
        """Фильтрация посещаемости по студенту"""
        client, user = auth_client
        url = reverse('attendance:list')
        
        response = client.get(url, {'student': student.id})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['student']['id'] == str(student.id)

    def test_list_attendance_filter_by_group(self, auth_client, attendance_record, group):
        """Фильтрация посещаемости по группе"""
        client, user = auth_client
        url = reverse('attendance:list')
        
        response = client.get(url, {'group': group.id})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['group']['id'] == str(group.id)

    def test_list_attendance_filter_by_status(self, auth_client, attendance_record):
        """Фильтрация посещаемости по статусу"""
        client, user = auth_client
        url = reverse('attendance:list')
        
        response = client.get(url, {'status': 'present'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['status'] == 'present'

    def test_list_attendance_unauthenticated(self, api_client):
        """Получение списка посещаемости неавторизованным пользователем"""
        url = reverse('attendance:list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAttendanceCreateView:
    """Тесты для создания записи посещаемости"""

    def test_create_attendance_enrolled_student(self, auth_client, student, group, enrollment):
        """Создание посещаемости для зачисленного студента"""
        client, user = auth_client
        url = reverse('attendance:create')
        
        data = {
            'enrollment_id': str(enrollment.id),
            'student_id': str(student.id),
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'status': 'present',
            'note': 'Отлично отработал'
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Attendance.objects.filter(id=response.data['id']).exists()

    def test_create_attendance_trial(self, auth_client, student, group):
        """Создание посещаемости для пробного занятия"""
        client, user = auth_client
        url = reverse('attendance:create')
        
        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'status': 'trial',
            'note': 'Понравилось, хочет продолжить'
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED

    def test_create_attendance_duplicate(self, auth_client, attendance_record):
        """Попытка создания дублирующейся посещаемости"""
        client, user = auth_client
        url = reverse('attendance:create')
        
        data = {
            'enrollment_id': str(attendance_record.enrollment.id),
            'student_id': str(attendance_record.student.id),
            'group_id': str(attendance_record.group.id),
            'lesson_date': str(attendance_record.lesson_date),
            'status': 'present'
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_attendance_wrong_status_for_trial(self, auth_client, student, group):
        """Создание посещаемости без enrollment с не-trial статусом"""
        client, user = auth_client
        url = reverse('attendance:create')
        
        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'status': 'present'  # Должен быть 'trial' без enrollment
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_attendance_unauthenticated(self, api_client, student, group):
        """Создание посещаемости неавторизованным пользователем"""
        url = reverse('attendance:create')
        
        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'status': 'trial'
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAttendanceDetailView:
    """Тесты для детального просмотра посещаемости"""

    def test_get_attendance_detail(self, auth_client, attendance_record):
        """Получение детальной информации о посещаемости"""
        client, user = auth_client
        url = reverse('attendance:detail', kwargs={'id': attendance_record.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(attendance_record.id)

    def test_get_attendance_not_found(self, auth_client):
        """Получение несуществующей записи"""
        client, user = auth_client
        import uuid
        url = reverse('attendance:detail', kwargs={'id': uuid.uuid4()})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_get_attendance_unauthenticated(self, api_client, attendance_record):
        """Получение записи неавторизованным пользователем"""
        url = reverse('attendance:detail', kwargs={'id': attendance_record.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAttendanceUpdateView:
    """Тесты для обновления посещаемости"""

    def test_update_attendance_status(self, auth_client, attendance_record):
        """Обновление статуса посещаемости"""
        client, user = auth_client
        url = reverse('attendance:update', kwargs={'id': attendance_record.id})
        
        data = {
            'status': 'late',
            'note': 'Опоздал на 15 минут'
        }
        
        response = client.put(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK, f"Response: {response.data}"
        attendance_record.refresh_from_db()
        assert attendance_record.status == 'late'

    def test_update_attendance_partial(self, auth_client, attendance_record):
        """Частичное обновление посещаемости"""
        client, user = auth_client
        url = reverse('attendance:update', kwargs={'id': attendance_record.id})
        
        data = {
            'note': 'Обновленная заметка'
        }
        
        response = client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        attendance_record.refresh_from_db()
        assert attendance_record.note == 'Обновленная заметка'

    def test_update_attendance_unauthenticated(self, api_client, attendance_record):
        """Обновление записи неавторизованным пользователем"""
        url = reverse('attendance:update', kwargs={'id': attendance_record.id})
        
        data = {'status': 'absent'}
        
        response = api_client.put(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAttendanceDeleteView:
    """Тесты для удаления посещаемости"""

    def test_delete_attendance_by_author(self, auth_client, attendance_record):
        """Удаление записи автором"""
        client, user = auth_client
        url = reverse('attendance:delete', kwargs={'id': attendance_record.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Attendance.objects.filter(id=attendance_record.id).exists()

    def test_delete_attendance_not_found(self, auth_client):
        """Удаление несуществующей записи"""
        client, user = auth_client
        import uuid
        url = reverse('attendance:delete', kwargs={'id': uuid.uuid4()})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_attendance_unauthenticated(self, api_client, attendance_record):
        """Удаление записи неавторизованным пользователем"""
        url = reverse('attendance:delete', kwargs={'id': attendance_record.id})
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAttendanceBulkCreateView:
    """Тесты для массового создания посещаемости"""

    def test_bulk_create_attendance(self, auth_client, group, enrollment, student):
        """Массовое создание посещаемости для группы"""
        client, user = auth_client
        url = reverse('attendance:bulk-create')

        data = {
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'attendances': [
                {'student_id': str(enrollment.student.id), 'status': 'present', 'note': ''}
            ]
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED, f"Response: {response.data}"
        assert len(response.data) >= 1

    def test_bulk_create_attendance_invalid_student(self, auth_client, group):
        """Массовое создание с невалидным студентом"""
        client, user = auth_client
        url = reverse('attendance:bulk-create')
        
        import uuid
        data = {
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'attendances': [
                {'student_id': str(uuid.uuid4()), 'status': 'present'}
            ]
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_bulk_create_unauthenticated(self, api_client, group):
        """Массовое создание неавторизованным пользователем"""
        url = reverse('attendance:bulk-create')
        
        data = {
            'group_id': str(group.id),
            'lesson_date': str(date.today()),
            'attendances': []
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAttendanceStatsView:
    """Тесты для статистики посещаемости"""

    def test_get_stats(self, auth_client, group, attendance_record):
        """Получение статистики посещаемости"""
        client, user = auth_client
        url = reverse('attendance:stats')
        
        response = client.get(url, {
            'group': str(group.id),
            'date_from': str(date.today() - timedelta(days=7)),
            'date_to': str(date.today() + timedelta(days=7))
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total' in response.data
        assert 'present' in response.data
        assert 'attendance_rate' in response.data

    def test_get_stats_missing_params(self, auth_client):
        """Получение статистики без обязательных параметров"""
        client, user = auth_client
        url = reverse('attendance:stats')
        
        response = client.get(url, {})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_get_stats_unauthenticated(self, api_client, group):
        """Получение статистики неавторизованным пользователем"""
        url = reverse('attendance:stats')
        
        response = api_client.get(url, {
            'group': str(group.id),
            'date_from': str(date.today() - timedelta(days=7)),
            'date_to': str(date.today() + timedelta(days=7))
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
