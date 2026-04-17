import pytest
from datetime import date, timedelta
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from people.models import Student, Mentor
from groups.models import Group, Enrollment
from catalog.models import Course, Room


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
def student(user_manager):
    """Создание студента"""
    return Student.objects.create(
        last_name='Иванов',
        first_name='Иван',
        phone='+996555123456',
        birth_date=date(2000, 5, 15),
        source='instagram',
        created_by=user_manager
    )


@pytest.fixture
def mentor():
    """Создание ментора"""
    return Mentor.objects.create(
        full_name='Алексей Менторов',
        phone='+996700654321',
        specializations=['Python', 'Django']
    )


# ==================== STUDENT TESTS ====================

@pytest.mark.django_db
class TestStudentListView:
    """Тесты для списка студентов"""

    def test_list_students_authenticated(self, auth_client, student):
        """Получение списка студентов авторизованным пользователем"""
        client, user = auth_client
        url = reverse('people:student-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_students_filter_by_source(self, auth_client, student):
        """Фильтрация студентов по источнику"""
        client, user = auth_client
        url = reverse('people:student-list')
        
        response = client.get(url, {'source': 'instagram'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['source'] == 'instagram'

    def test_list_students_search(self, auth_client, student):
        """Поиск студентов"""
        client, user = auth_client
        url = reverse('people:student-list')
        
        response = client.get(url, {'search': 'Иванов'})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_list_students_unauthenticated(self, api_client):
        """Получение списка студентов неавторизованным пользователем"""
        url = reverse('people:student-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestStudentCreateView:
    """Тесты для создания студента"""

    def test_create_student_authenticated(self, auth_client):
        """Создание студента авторизованным пользователем"""
        client, user = auth_client
        url = reverse('people:student-create')
        
        data = {
            'last_name': 'Петров',
            'first_name': 'Петр',
            'middle_name': 'Петрович',
            'phone': '+996555987654',
            'parent_phone': '+996700987654',
            'birth_date': '2001-06-20',
            'source': 'recommendation',
            'comment': 'Рекомендован другом'
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Student.objects.filter(id=response.data['id']).exists()

    def test_create_student_invalid_phone(self, auth_client):
        """Создание студента с невалидным телефоном"""
        client, user = auth_client
        url = reverse('people:student-create')
        
        data = {
            'last_name': 'Сидоров',
            'first_name': 'Сидор',
            'phone': '555123456',  # Без +
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'phone' in response.data

    def test_create_student_duplicate_phone(self, auth_client, student):
        """Создание студента с дублирующимся телефоном"""
        client, user = auth_client
        url = reverse('people:student-create')
        
        data = {
            'last_name': 'Дубликатов',
            'first_name': 'Дубль',
            'phone': student.phone,  # Тот же телефон
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'phone' in response.data

    def test_create_student_unauthenticated(self, api_client):
        """Создание студента неавторизованным пользователем"""
        url = reverse('people:student-create')
        
        data = {
            'last_name': 'Тестов',
            'first_name': 'Тест',
            'phone': '+996555000000'
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestStudentDetailView:
    """Тесты для детального просмотра студента"""

    def test_get_student_detail(self, auth_client, student):
        """Получение детальной информации о студенте"""
        client, user = auth_client
        url = reverse('people:student-detail', kwargs={'id': student.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(student.id)
        assert 'age' in response.data
        assert 'enrollments_count' in response.data

    def test_get_student_unauthenticated(self, api_client, student):
        """Получение студента неавторизованным пользователем"""
        url = reverse('people:student-detail', kwargs={'id': student.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestStudentUpdateView:
    """Тесты для обновления студента"""

    def test_update_student_authenticated(self, auth_client, student):
        """Обновление студента авторизованным пользователем"""
        client, user = auth_client
        url = reverse('people:student-update', kwargs={'id': student.id})
        
        data = {
            'last_name': 'Иванов-Новый',
            'phone': '+996555111222'
        }
        
        response = client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        student.refresh_from_db()
        assert student.last_name == 'Иванов-Новый'

    def test_update_student_unauthenticated(self, api_client, student):
        """Обновление студента неавторизованным пользователем"""
        url = reverse('people:student-update', kwargs={'id': student.id})
        
        data = {'last_name': 'Новый'}
        
        response = api_client.patch(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestStudentDeleteView:
    """Тесты для удаления студента"""

    def test_delete_student_without_enrollments(self, auth_client, student):
        """Удаление студента без зачислений"""
        client, user = auth_client
        url = reverse('people:student-delete', kwargs={'id': student.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Student.objects.filter(id=student.id).exists()

    def test_delete_student_with_enrollments(self, auth_client, student, user_manager):
        """Попытка удаления студента с зачислениями"""
        client, user = auth_client
        
        # Создаём курс, ментора, комнату и группу
        course = Course.objects.create(name='Test Course', category='it', default_price=5000)
        mentor = Mentor.objects.create(full_name='Test Mentor', phone='+996700000000')
        room = Room.objects.create(name='Room 1', capacity=10)
        group = Group.objects.create(
            course=course, mentor=mentor, room=room,
            name='Test Group', max_students=10,
            started_at=date.today()
        )
        
        # Создаём зачисление
        Enrollment.objects.create(
            student=student, group=group,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        url = reverse('people:student-delete', kwargs={'id': student.id})
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить студента с активными зачислениями' in str(response.data)


# ==================== MENTOR TESTS ====================

@pytest.mark.django_db
class TestMentorListView:
    """Тесты для списка менторов"""

    def test_list_mentors_authenticated(self, auth_client, mentor):
        """Получение списка менторов авторизованным пользователем"""
        client, user = auth_client
        url = reverse('people:mentor-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_mentors_filter_by_active(self, auth_client, mentor):
        """Фильтрация менторов по активности"""
        client, user = auth_client
        url = reverse('people:mentor-list')
        
        response = client.get(url, {'is_active': True})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['is_active'] is True

    def test_list_mentors_unauthenticated(self, api_client):
        """Получение списка менторов неавторизованным пользователем"""
        url = reverse('people:mentor-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMentorCreateView:
    """Тесты для создания ментора"""

    def test_create_mentor_authenticated(self, auth_client):
        """Создание ментора авторизованным пользователем"""
        client, user = auth_client
        url = reverse('people:mentor-create')
        
        data = {
            'full_name': 'Новый Ментор',
            'phone': '+996700111222',
            'specializations': ['Java', 'Spring'],
            'is_active': True
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED, f"Response: {response.data}"
        assert Mentor.objects.filter(id=response.data['id']).exists()

    def test_create_mentor_invalid_specializations(self, auth_client):
        """Создание ментора с невалидными специализациями"""
        client, user = auth_client
        url = reverse('people:mentor-create')
        
        data = {
            'full_name': 'Тест Ментор',
            'phone': '+996700333444',
            'specializations': 'Not a list'  # Должен быть список
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'specializations' in response.data

    def test_create_mentor_unauthenticated(self, api_client):
        """Создание ментора неавторизованным пользователем"""
        url = reverse('people:mentor-create')

        data = {
            'full_name': 'Тест Ментор',
            'phone': '+996700555666',
            'specializations': ['Python']
        }

        response = api_client.post(url, data)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_mentor_generates_user(self, auth_client):
        """При создании ментора автоматически создаётся User"""
        client, user = auth_client
        url = reverse('people:mentor-create')

        data = {
            'full_name': 'Иванов Иван',
            'phone': '+996700999111',
            'specializations': ['Python'],
            'is_active': True
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert 'generated_credentials' in response.data
        assert 'username' in response.data['generated_credentials']
        assert 'password' in response.data['generated_credentials']

        # Проверяем что User создан
        from accounts.models import User
        mentor = Mentor.objects.get(id=response.data['id'])
        assert User.objects.filter(mentor_profile=mentor).exists()

        user = User.objects.get(mentor_profile=mentor)
        assert user.role == User.Role.MENTOR
        assert user.username == response.data['generated_credentials']['username']


@pytest.mark.django_db
class TestMentorDetailView:
    """Тесты для детального просмотра ментора"""

    def test_get_mentor_detail(self, auth_client, mentor):
        """Получение детальной информации о менторе"""
        client, user = auth_client
        url = reverse('people:mentor-detail', kwargs={'id': mentor.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(mentor.id)
        assert 'groups_count' in response.data

    def test_get_mentor_unauthenticated(self, api_client, mentor):
        """Получение ментора неавторизованным пользователем"""
        url = reverse('people:mentor-detail', kwargs={'id': mentor.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMentorUpdateView:
    """Тесты для обновления ментора"""

    def test_update_mentor_authenticated(self, auth_client, mentor):
        """Обновление ментора авторизованным пользователем"""
        client, user = auth_client
        url = reverse('people:mentor-update', kwargs={'id': mentor.id})
        
        data = {
            'full_name': 'Обновлённый Ментор',
            'specializations': ['Python', 'Django', 'DRF']
        }
        
        response = client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        mentor.refresh_from_db()
        assert mentor.full_name == 'Обновлённый Ментор'

    def test_update_mentor_unauthenticated(self, api_client, mentor):
        """Обновление ментора неавторизованным пользователем"""
        url = reverse('people:mentor-update', kwargs={'id': mentor.id})
        
        data = {'full_name': 'Новое имя'}
        
        response = api_client.patch(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMentorDeleteView:
    """Тесты для удаления ментора"""

    def test_delete_mentor_without_groups(self, auth_client, mentor):
        """Удаление ментора без групп"""
        client, user = auth_client
        url = reverse('people:mentor-delete', kwargs={'id': mentor.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Mentor.objects.filter(id=mentor.id).exists()

    def test_delete_mentor_with_groups(self, auth_client, mentor):
        """Попытка удаления ментора с группами"""
        client, user = auth_client
        
        # Создаём курс, комнату и группу для этого ментора
        course = Course.objects.create(name='Test Course', category='it', default_price=5000)
        room = Room.objects.create(name='Room 1', capacity=10)
        Group.objects.create(
            course=course, mentor=mentor, room=room,
            name='Test Group', max_students=10,
            started_at=date.today()
        )
        
        url = reverse('people:mentor-delete', kwargs={'id': mentor.id})
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить ментора с активными группами' in str(response.data)


# ==================== FINANCIAL STATISTICS TESTS ====================

from finance.models import Invoice, Payment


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
def group(course, mentor, room):
    """Создание группы"""
    return Group.objects.create(
        course=course,
        mentor=mentor,
        room=room,
        name='Python Group 1',
        max_students=12,
        schedule=[{'day': 'monday', 'time': '18:00'}],
        started_at=date.today()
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
def overdue_invoice(enrollment, user_manager):
    """Создание просроченного счёта"""
    return Invoice.objects.create(
        enrollment=enrollment,
        student=enrollment.student,
        type=Invoice.Type.MONTHLY,
        amount=5000,
        period_start=date.today() - timedelta(days=60),
        period_end=date.today() - timedelta(days=30),
        due_date=date.today() - timedelta(days=10),  # Просрочен на 10 дней
        created_by=user_manager
    )


@pytest.fixture
def partial_payment(overdue_invoice, enrollment, user_manager):
    """Создание частичного платежа"""
    return Payment.objects.create(
        invoice=overdue_invoice,
        student=enrollment.student,
        amount=2000,
        paid_at=date.today() - timedelta(days=5),
        accepted_by=user_manager
    )


@pytest.mark.django_db
class TestStudentFinancialStats:
    """Тесты для финансовой статистики студента"""

    def test_get_financial_stats(self, auth_client, student, enrollment, overdue_invoice, partial_payment):
        """Получение финансовой статистики студента"""
        client, user = auth_client
        url = reverse('people:student-financial-stats', kwargs={'id': student.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        # Проверяем основные поля
        assert 'total_invoiced' in data
        assert 'total_paid' in data
        assert 'balance' in data
        assert 'is_overdue' in data
        assert 'overdue_days' in data
        assert 'overdue_amount' in data
        assert 'total_pending' in data
        assert 'active_enrollments_count' in data
        
        # Проверяем расчёты
        assert data['total_invoiced'] == 5000
        assert data['total_paid'] == 2000
        assert data['balance'] == 3000
        assert data['is_overdue'] is True
        assert data['overdue_days'] == 10
        assert data['overdue_amount'] == 3000
        assert data['active_enrollments_count'] == 1

    def test_get_financial_stats_no_activity(self, auth_client, student):
        """Финансовая статистика студента без активности"""
        client, user = auth_client
        url = reverse('people:student-financial-stats', kwargs={'id': student.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        assert data['total_invoiced'] == 0
        assert data['total_paid'] == 0
        assert data['balance'] == 0
        assert data['is_overdue'] is False
        assert data['overdue_days'] == 0
        assert data['active_enrollments_count'] == 0

    def test_get_financial_stats_multiple_enrollments(self, auth_client, student, user_manager):
        """Финансовая статистика с несколькими зачислениями"""
        client, user = auth_client
        
        # Создаём первое зачисление и счёт
        course1 = Course.objects.create(name='Python Developer', category='it', default_price=5000)
        mentor1 = Mentor.objects.create(full_name='Python Mentor', phone='+996700111222')
        room1 = Room.objects.create(name='Room 101', capacity=15)
        group1 = Group.objects.create(
            course=course1, mentor=mentor1, room=room1,
            name='Python Group 1', max_students=12,
            started_at=date.today()
        )
        enrollment1 = Enrollment.objects.create(
            student=student, group=group1,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        Invoice.objects.create(
            enrollment=enrollment1,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today(),
            period_end=date.today() + timedelta(days=30),
            due_date=date.today() + timedelta(days=10),
            created_by=user_manager
        )
        
        # Создаём второе зачисление и счёт
        course2 = Course.objects.create(name='Java Developer', category='it', default_price=6000)
        mentor2 = Mentor.objects.create(full_name='Java Mentor', phone='+996700111333')
        room2 = Room.objects.create(name='Room 202', capacity=20)
        group2 = Group.objects.create(
            course=course2, mentor=mentor2, room=room2,
            name='Java Group 1', max_students=15,
            started_at=date.today()
        )
        enrollment2 = Enrollment.objects.create(
            student=student, group=group2,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        Invoice.objects.create(
            enrollment=enrollment2,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=6000,
            period_start=date.today(),
            period_end=date.today() + timedelta(days=30),
            due_date=date.today() + timedelta(days=10),
            created_by=user_manager
        )
        
        url = reverse('people:student-financial-stats', kwargs={'id': student.id})
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        assert data['total_invoiced'] == 11000  # 5000 + 6000
        assert data['active_enrollments_count'] == 2

    def test_get_financial_stats_unauthenticated(self, api_client, student):
        """Получение финансовой статистики неавторизованным пользователем"""
        url = reverse('people:student-financial-stats', kwargs={'id': student.id})
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_financial_stats_fully_paid(self, auth_client, student, enrollment, user_manager):
        """Финансовая статистика при полной оплате"""
        client, user = auth_client
        
        # Создаём счёт с дедлайном в будущем
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today(),
            period_end=date.today() + timedelta(days=30),
            due_date=date.today() + timedelta(days=10),
            created_by=user_manager
        )
        
        # Создаём платёж на полную сумму
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=5000,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        url = reverse('people:student-financial-stats', kwargs={'id': student.id})
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        assert data['total_invoiced'] == 5000
        assert data['total_paid'] == 5000
        assert data['balance'] == 0
        assert data['is_overdue'] is False
        assert data['overdue_days'] == 0

    def test_financial_model_properties(self, student, enrollment, overdue_invoice, partial_payment, user_manager):
        """Тест свойств модели Student"""
        # Проверяем свойства
        assert student.total_invoiced == 5000
        assert student.total_paid == 2000
        assert student.balance == 3000
        assert student.is_overdue is True
        assert student.overdue_days == 10
        assert student.overdue_amount == 3000
