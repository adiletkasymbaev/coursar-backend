import pytest
from datetime import date, timedelta
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone

from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room
from groups.models import Group, Enrollment
from attendance.models import Attendance, MentorAttendance, MentorQRToken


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


# ==================== MENTOR ATTENDANCE TESTS ====================

@pytest.fixture
def mentor_with_user():
    """Ментор с учётной записью"""
    mentor = Mentor.objects.create(
        full_name='Тестов Ментор',
        phone='+996700999888',
        specializations=['Python']
    )
    user = User.objects.create_user(
        username='testov_m',
        password='testpass123',
        first_name='Ментор',
        last_name='Тестов',
        role=User.Role.MENTOR,
        mentor_profile=mentor
    )
    return mentor, user


@pytest.mark.django_db
class TestMentorAttendanceList:
    """Тесты списка посещений менторов"""

    def test_list_attendance(self, auth_client, mentor_with_user):
        """Получение списка посещений"""
        mentor, _ = mentor_with_user
        MentorAttendance.objects.create(
            mentor=mentor,
            visit_date=date.today(),
            check_in=timezone.now()
        )
        client, user = auth_client
        url = reverse('attendance:mentor-attendance-list')

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_list_unauthenticated(self, api_client):
        """Неавторизованный доступ"""
        url = reverse('attendance:mentor-attendance-list')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMentorQRToken:
    """Тесты QR-токенов"""

    def test_create_qr_token_by_manager(self, auth_client, mentor_with_user):
        """Менеджер создаёт QR-токен для ментора"""
        mentor, _ = mentor_with_user
        client, user = auth_client
        url = reverse('attendance:mentor-qr-token')

        response = client.post(url, {'mentor_id': str(mentor.id)}, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert 'token' in response.data
        assert 'qr_url' in response.data
        assert response.data['mentor_name'] == mentor.full_name

    def test_create_qr_token_invalid_mentor(self, auth_client):
        """QR для несуществующего ментора"""
        client, user = auth_client
        url = reverse('attendance:mentor-qr-token')

        response = client.post(url, {'mentor_id': '00000000-0000-0000-0000-000000000000'}, format='json')

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_qr_token_missing_mentor_id(self, auth_client):
        """Без mentor_id = ошибка"""
        client, user = auth_client
        url = reverse('attendance:mentor-qr-token')

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_qr_token_by_mentor_forbidden(self, mentor_with_user):
        """Ментор НЕ может создавать QR (только менеджер)"""
        mentor, mentor_user = mentor_with_user
        client = APIClient()
        client.force_authenticate(user=mentor_user)
        url = reverse('attendance:mentor-qr-token')

        response = client.post(url, {'mentor_id': str(mentor.id)}, format='json')

        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestMentorQRScan:
    """Тесты сканирования QR-кода"""

    def test_scan_check_in(self, mentor_with_user):
        """Первый скан = приход"""
        mentor, _ = mentor_with_user
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokencheckintest001',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})

        response = APIClient().get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['action'] == 'check_in'
        assert response.data['attendance']['mentor']['id'] == str(mentor.id)

        token.refresh_from_db()
        assert token.is_used is True

        attendance = MentorAttendance.objects.get(mentor=mentor, visit_date=date.today())
        assert attendance.check_in is not None

    def test_scan_check_out(self, mentor_with_user):
        """Второй скан = уход"""
        mentor, _ = mentor_with_user

        token1 = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokencheckin002',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        url1 = reverse('attendance:mentor-qr-scan', kwargs={'token': token1.token})
        APIClient().get(url1)

        token2 = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokencheckout003',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        url2 = reverse('attendance:mentor-qr-scan', kwargs={'token': token2.token})
        response = APIClient().get(url2)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['action'] == 'check_out'

        attendance = MentorAttendance.objects.get(mentor=mentor, visit_date=date.today())
        assert attendance.check_out is not None

    def test_scan_already_done_today(self, mentor_with_user):
        """Третий скан в тот же день = ошибка"""
        mentor, _ = mentor_with_user
        MentorAttendance.objects.create(
            mentor=mentor,
            visit_date=date.today(),
            check_in=timezone.now() - timezone.timedelta(hours=3),
            check_out=timezone.now() - timezone.timedelta(hours=2)
        )
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokenthirdscan004',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})
        response = APIClient().get(url)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'уже отметили' in response.data['detail'].lower()

    def test_scan_used_token(self):
        """Использованный токен = ошибка"""
        mentor = Mentor.objects.create(full_name='Test', phone='+996700000001', specializations=[])
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokenused005',
            expires_at=timezone.now() + timezone.timedelta(minutes=10),
            is_used=True
        )
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})
        response = APIClient().get(url)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'уже использован' in response.data['detail'].lower()

    def test_scan_expired_token(self, mentor_with_user):
        """Истёкший токен = ошибка"""
        mentor, _ = mentor_with_user
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokenexpired006',
            expires_at=timezone.now() - timezone.timedelta(minutes=1)
        )
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})
        response = APIClient().get(url)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'истёк' in response.data['detail'].lower()

    def test_scan_device_mismatch(self, mentor_with_user):
        """Скан с другого устройства после привязки = ошибка"""
        mentor, _ = mentor_with_user
        # Токен уже привязан к устройству
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokendevicemismatch007',
            expires_at=timezone.now() + timezone.timedelta(minutes=10),
            device_fingerprint='original_device_hash_12345'
        )
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})
        response = APIClient().get(url)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'другому устройству' in response.data['detail'].lower()

    def test_scan_token_not_found(self):
        """Несуществующий токен = 404"""
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': 'nonexistent-token'})
        response = APIClient().get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestMentorAttendanceStats:
    """Тесты статистики посещений менторов"""

    def test_stats(self, auth_client, mentor_with_user):
        """Получение статистики"""
        mentor, _ = mentor_with_user
        today = date.today()
        for i in range(5):
            MentorAttendance.objects.create(
                mentor=mentor,
                visit_date=today - timedelta(days=i),
                check_in=timezone.now() - timedelta(days=i, hours=2),
                check_out=timezone.now() - timedelta(days=i, hours=1)
            )

        client, user = auth_client
        url = reverse('attendance:mentor-attendance-stats')

        response = client.get(url, {
            'date_from': str(today - timedelta(days=7)),
            'date_to': str(today),
        })

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1
        stat = response.data[0]
        assert stat['total_days'] == 5
        assert stat['total_check_ins'] == 5
        assert stat['total_check_outs'] == 5

    def test_stats_missing_params(self, auth_client):
        """Без обязательных параметров = ошибка"""
        client, user = auth_client
        url = reverse('attendance:mentor-attendance-stats')
        response = client.get(url)
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== NEW FEATURE TESTS ====================

@pytest.fixture
def user_director():
    """Директор"""
    return User.objects.create_user(
        username='director_test',
        password='testpass123',
        email='director@test.com',
        first_name='Директор',
        last_name='Руководящий',
        role=User.Role.DIRECTOR
    )


@pytest.fixture
def auth_director_client(api_client, user_director):
    """Авторизованный клиент-директор"""
    refresh = RefreshToken.for_user(user_director)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_director


@pytest.fixture
def mentor_attendance_record(mentor):
    """Запись посещения ментора"""
    return MentorAttendance.objects.create(
        mentor=mentor,
        visit_date=date.today(),
        check_in=timezone.now() - timezone.timedelta(hours=3),
        check_out=timezone.now() - timezone.timedelta(hours=1)
    )


@pytest.mark.django_db
class TestMentorAttendanceCancel:
    """Тесты отмены посещения"""

    def test_cancel_by_director(self, auth_director_client, mentor, mentor_attendance_record):
        """Директор отменяет посещение"""
        client, user = auth_director_client
        url = reverse('attendance:mentor-attendance-cancel', kwargs={'id': mentor_attendance_record.id})

        response = client.post(url, {'cancellation_note': 'Ментор был болен'}, format='json')

        assert response.status_code == status.HTTP_200_OK, f"Response: {response.data}"
        mentor_attendance_record.refresh_from_db()
        assert mentor_attendance_record.is_cancelled is True
        assert mentor_attendance_record.cancelled_by == user
        assert mentor_attendance_record.cancellation_note

    def test_cancel_by_manager_forbidden(self, auth_client, mentor_attendance_record):
        """Менеджер НЕ может отменять посещения"""
        client, user = auth_client
        url = reverse('attendance:mentor-attendance-cancel', kwargs={'id': mentor_attendance_record.id})

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_cancel_already_cancelled(self, auth_director_client, mentor_attendance_record):
        """Повторная отмена = ошибка"""
        client, user = auth_director_client
        mentor_attendance_record.cancelled_by = user
        mentor_attendance_record.save()
        url = reverse('attendance:mentor-attendance-cancel', kwargs={'id': mentor_attendance_record.id})

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_cancel_not_found(self, auth_director_client):
        """Отмена несуществующего посещения"""
        import uuid
        client, user = auth_director_client
        url = reverse('attendance:mentor-attendance-cancel', kwargs={'id': uuid.uuid4()})

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestMentorAttendanceArchive:
    """Тесты архивации посещения"""

    def test_archive_by_manager(self, auth_client, mentor_attendance_record):
        """Менеджер архивирует посещение"""
        client, user = auth_client
        url = reverse('attendance:mentor-attendance-archive', kwargs={'id': mentor_attendance_record.id})

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_200_OK
        mentor_attendance_record.refresh_from_db()
        assert mentor_attendance_record.is_archived is True

    def test_unarchive(self, auth_client, mentor_attendance_record):
        """Разархивировать посещение"""
        mentor_attendance_record.is_archived = True
        mentor_attendance_record.save()
        client, user = auth_client
        url = reverse('attendance:mentor-attendance-archive', kwargs={'id': mentor_attendance_record.id})

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_200_OK
        mentor_attendance_record.refresh_from_db()
        assert mentor_attendance_record.is_archived is False

    def test_archive_not_found(self, auth_client):
        """Архивация несуществующего посещения"""
        import uuid
        client, user = auth_client
        url = reverse('attendance:mentor-attendance-archive', kwargs={'id': uuid.uuid4()})

        response = client.post(url, {}, format='json')

        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestUsersWithRoles:
    """Тесты эндпоинта пользователей с ролями"""

    def test_list_users(self, auth_client, user_manager, user_mentor, user_director):
        """Получение списка всех пользователей"""
        client, user = auth_client
        url = reverse('attendance:users-with-roles')

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 3

    def test_filter_by_role(self, auth_client, user_mentor):
        """Фильтр по роли mentor"""
        client, user = auth_client
        url = reverse('attendance:users-with-roles')

        response = client.get(url, {'role': 'mentor'})

        assert response.status_code == status.HTTP_200_OK
        for u in response.data['results']:
            assert u['role'] == 'mentor'

    def test_filter_has_mentor_profile(self, auth_client, user_mentor, user_manager):
        """Фильтр только с mentor_profile"""
        client, user = auth_client
        url = reverse('attendance:users-with-roles')

        response = client.get(url, {'has_mentor_profile': 'true'})

        assert response.status_code == status.HTTP_200_OK
        for u in response.data['results']:
            assert u['mentor_profile'] is not None


@pytest.mark.django_db
class TestUserAttendances:
    """Тесты эндпоинта посещений конкретного пользователя"""

    def test_user_attendances(self, auth_client, user_mentor):
        """Получение посещений пользователя через mentor_profile"""
        mentor = user_mentor.mentor_profile
        MentorAttendance.objects.create(
            mentor=mentor,
            visit_date=date.today(),
            check_in=timezone.now()
        )
        client, user = auth_client
        url = reverse('attendance:user-attendances', kwargs={'user_id': user_mentor.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_user_without_mentor_profile(self, auth_client, user_manager):
        """Пользователь без mentor_profile = пустой список"""
        client, user = auth_client
        url = reverse('attendance:user-attendances', kwargs={'user_id': user_manager.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 0

    def test_user_not_found(self, auth_client):
        """Несуществующий пользователь"""
        client, user = auth_client
        url = reverse('attendance:user-attendances', kwargs={'user_id': 99999})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 0


@pytest.mark.django_db
class TestTodayAttendances:
    """Тесты эндпоинта посещений за сегодня"""

    def test_today_attendances(self, auth_client, mentor):
        """Получение посещений за сегодня"""
        today = date.today()
        MentorAttendance.objects.create(
            mentor=mentor,
            visit_date=today,
            check_in=timezone.now()
        )
        # Запись за вчера — не должна попасть
        MentorAttendance.objects.create(
            mentor=mentor,
            visit_date=today - timedelta(days=1),
            check_in=timezone.now() - timedelta(days=1)
        )
        client, user = auth_client
        url = reverse('attendance:today-attendances')

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['visit_date'] == str(today)


@pytest.mark.django_db
class TestQRScanAuthentication:
    """Тесты аутентификации при сканировании QR"""

    def test_scan_with_mentor_profile(self, mentor_with_user):
        """Ментор сканирует QR со своего аккаунта — успех"""
        mentor, mentor_user = mentor_with_user
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokenauthcheck001',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        client = APIClient()
        client.force_authenticate(user=mentor_user)
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['action'] == 'check_in'

    def test_scan_wrong_mentor_profile(self, mentor_with_user, user_manager):
        """Менеджер сканирует QR для ментора — ошибка (нет mentor_profile или не тот)"""
        mentor, _ = mentor_with_user
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokenwrongmentor002',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        client = APIClient()
        client.force_authenticate(user=user_manager)
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})

        response = client.get(url)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_scan_no_mentor_profile(self, auth_client):
        """Пользователь без mentor_profile — ошибка"""
        mentor = Mentor.objects.create(
            full_name='Another Mentor',
            phone='+996700000099',
            specializations=[]
        )
        token = MentorQRToken.objects.create(
            mentor=mentor,
            token='tokennomentorprofile003',
            expires_at=timezone.now() + timezone.timedelta(minutes=10)
        )
        client, user = auth_client
        url = reverse('attendance:mentor-qr-scan', kwargs={'token': token.token})

        response = client.get(url)

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert 'нет привязанного профиля' in response.data['detail'].lower()
