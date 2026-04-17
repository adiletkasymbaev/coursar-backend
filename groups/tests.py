import pytest
from datetime import date, timedelta, datetime
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room
from groups.models import Group, Enrollment, Schedule
from finance.models import Invoice, Payment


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
        specializations=['Python', 'Django']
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
def group(course, mentor, room):
    """Создание группы"""
    return Group.objects.create(
        course=course,
        mentor=mentor,
        room=room,
        name='Python Group 1',
        max_students=12,
        schedule=[{'day': 'monday', 'time': '18:00'}],
        started_at=date.today() + timedelta(days=7)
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


# ==================== FINANCIAL TESTS FIXTURES ====================

@pytest.fixture
def invoice(enrollment, user_manager):
    """Создание счёта с дедлайном в прошлом (просроченный)"""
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
def invoice_future(enrollment, user_manager):
    """Создание счёта с дедлайном в будущем"""
    return Invoice.objects.create(
        enrollment=enrollment,
        student=enrollment.student,
        type=Invoice.Type.MONTHLY,
        amount=5000,
        period_start=date.today(),
        period_end=date.today() + timedelta(days=30),
        due_date=date.today() + timedelta(days=10),  # Дедлайн в будущем
        created_by=user_manager
    )


@pytest.fixture
def payment(invoice, student, user_manager):
    """Создание платежа"""
    return Payment.objects.create(
        invoice=invoice,
        student=student,
        amount=2000,
        paid_at=date.today() - timedelta(days=5),
        accepted_by=user_manager
    )


# ==================== GROUP INVOICE CREATION TESTS ====================

@pytest.mark.django_db
class TestGroupInvoiceCreateView:
    """Тесты для массового создания счетов группе"""

    def test_create_invoices_for_group(self, auth_client, group, student, user_manager):
        """Массовое создание счетов группе"""
        client, user = auth_client
        
        # Создаём зачисление
        enrollment = Enrollment.objects.create(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
            'note': 'Оплата за месяц'
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['created_count'] == 1
        assert response.data['skipped_count'] == 0
        assert len(response.data['invoices']) == 1
        
        # Проверяем что счёт создан
        invoice = Invoice.objects.get(id=response.data['invoices'][0]['id'])
        assert invoice.student == student
        assert invoice.enrollment == enrollment
        assert invoice.amount == group.course.default_price  # 5000
        assert invoice.type == Invoice.Type.MONTHLY
        
    def test_create_invoices_with_custom_price(self, auth_client, group, student, user_manager):
        """Создание счетов с кастомной ценой у зачисления"""
        client, user = auth_client
        
        # Создаём зачисление с кастомной ценой
        enrollment = Enrollment.objects.create(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            custom_price=4500,  # Кастомная цена
            created_by=user_manager
        )
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        invoice = Invoice.objects.get(id=response.data['invoices'][0]['id'])
        assert invoice.amount == 4500  # Должна взяться кастомная цена
        
    def test_create_invoices_multiple_students(self, auth_client, group, student, user_manager):
        """Создание счетов нескольким студентам"""
        client, user = auth_client
        
        # Создаём зачисление для student из фикстуры
        Enrollment.objects.create(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        # Создаём ещё 2 студентов с зачислениями
        student1 = Student.objects.create(
            last_name='Петров',
            first_name='Петр',
            phone='+996555111222',
            birth_date=date(2001, 6, 15),
            created_by=user_manager
        )
        student2 = Student.objects.create(
            last_name='Сидоров',
            first_name='Сидор',
            phone='+996555333444',
            birth_date=date(2002, 7, 20),
            created_by=user_manager
        )
        
        Enrollment.objects.create(
            student=student1,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        Enrollment.objects.create(
            student=student2,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['created_count'] == 3  # student + student1 + student2
        assert len(response.data['invoices']) == 3
        
    def test_create_invoices_skip_inactive_students(self, auth_client, group, student, user_manager):
        """Пропуск неактивных студентов"""
        client, user = auth_client
        
        # Создаём активное и замороженное зачисления
        Enrollment.objects.create(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        student2 = Student.objects.create(
            last_name='Петров',
            first_name='Петр',
            phone='+996555111222',
            birth_date=date(2001, 6, 15),
            created_by=user_manager
        )
        Enrollment.objects.create(
            student=student2,
            group=group,
            status=Enrollment.Status.FROZEN,  # Заморожен
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['created_count'] == 1  # Только активный
        
    def test_create_invoices_skip_existing(self, auth_client, group, student, user_manager):
        """Пропуск уже существующих счетов на тот же период"""
        client, user = auth_client
        
        enrollment = Enrollment.objects.create(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        # Создаём существующий счёт
        Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today(),
            period_end=date.today() + timedelta(days=30),
            due_date=date.today() + timedelta(days=10),
            created_by=user_manager
        )
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['created_count'] == 0
        assert response.data['skipped_count'] == 1
        
    def test_create_invoices_no_active_students(self, auth_client, group):
        """Попытка создания счетов для группы без активных студентов"""
        client, user = auth_client
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'В группе нет активных студентов' in str(response.data)
        
    def test_create_invoices_group_not_found(self, auth_client):
        """Попытка создания счетов для несуществующей группы"""
        client, user = auth_client
        
        import uuid
        fake_id = uuid.uuid4()
        url = reverse('groups:group-create-invoices', kwargs={'id': fake_id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
    def test_create_invoices_invalid_dates(self, auth_client, group, student, user_manager):
        """Попытка создания счетов с невалидными датами"""
        client, user = auth_client
        
        Enrollment.objects.create(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        # period_end раньше period_start
        data = {
            'period_start': str(date.today() + timedelta(days=30)),
            'period_end': str(date.today()),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'period_start' in response.data
        
    def test_create_invoices_unauthenticated(self, api_client, group):
        """Попытка создания счетов неавторизованным пользователем"""
        url = reverse('groups:group-create-invoices', kwargs={'id': group.id})
        
        data = {
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ==================== GROUP TESTS ====================

@pytest.mark.django_db
class TestGroupListView:
    """Тесты для списка групп"""

    def test_list_groups_authenticated(self, auth_client, group):
        """Получение списка групп авторизованным пользователем"""
        client, user = auth_client
        url = reverse('groups:group-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_groups_filter_by_course(self, auth_client, group, course):
        """Фильтрация групп по курсу"""
        client, user = auth_client
        url = reverse('groups:group-list')
        
        response = client.get(url, {'course': course.id})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['course']['id'] == str(course.id)

    def test_list_groups_filter_by_status(self, auth_client, group):
        """Фильтрация групп по статусу"""
        client, user = auth_client
        url = reverse('groups:group-list')
        
        response = client.get(url, {'status': 'recruiting'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['status'] == 'recruiting'

    def test_list_groups_unauthenticated(self, api_client):
        """Получение списка групп неавторизованным пользователем"""
        url = reverse('groups:group-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestGroupCreateView:
    """Тесты для создания группы"""

    def test_create_group_authenticated(self, auth_client, course, mentor, room):
        """Создание группы авторизованным пользователем"""
        client, user = auth_client
        url = reverse('groups:group-create')
        
        import json
        data = {
            'name': 'Python Group 2',
            'course_id': str(course.id),
            'mentor_id': str(mentor.id),
            'room_id': str(room.id),
            'default_price': 5500,
            'max_students': 15,
            'schedule': json.dumps([{'day': 'tuesday', 'time': '19:00'}]),
            'started_at': str(date.today() + timedelta(days=14)),
            'status': 'recruiting'
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED, f"Response: {response.data}"
        assert Group.objects.filter(id=response.data['id']).exists()

    def test_create_group_past_date(self, auth_client, course, mentor, room):
        """Создание группы с датой в прошлом (разрешено)"""
        client, user = auth_client
        url = reverse('groups:group-create')

        data = {
            'name': 'Past Group',
            'course_id': str(course.id),
            'mentor_id': str(mentor.id),
            'room_id': str(room.id),
            'max_students': 10,
            'started_at': str(date.today() - timedelta(days=7))  # В прошлом - теперь разрешено
        }

        response = client.post(url, data, format='json')

        # Теперь это должно работать
        assert response.status_code == status.HTTP_201_CREATED
        assert Group.objects.filter(id=response.data['id']).exists()

    def test_create_group_unauthenticated(self, api_client, course, mentor, room):
        """Создание группы неавторизованным пользователем"""
        url = reverse('groups:group-create')
        
        data = {
            'name': 'Test Group',
            'course_id': str(course.id),
            'mentor_id': str(mentor.id),
            'room_id': str(room.id),
            'max_students': 10,
            'started_at': str(date.today() + timedelta(days=7))
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestGroupDetailView:
    """Тесты для детального просмотра группы"""

    def test_get_group_detail(self, auth_client, group):
        """Получение детальной информации о группе"""
        client, user = auth_client
        url = reverse('groups:group-detail', kwargs={'id': group.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(group.id)
        assert 'active_students_count' in response.data

    def test_get_group_unauthenticated(self, api_client, group):
        """Получение группы неавторизованным пользователем"""
        url = reverse('groups:group-detail', kwargs={'id': group.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestGroupDeleteView:
    """Тесты для удаления группы"""

    def test_delete_group_without_enrollments(self, auth_client, group):
        """Удаление группы без зачислений"""
        client, user = auth_client
        url = reverse('groups:group-delete', kwargs={'id': group.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Group.objects.filter(id=group.id).exists()

    def test_delete_group_with_enrollments(self, auth_client, enrollment):
        """Попытка удаления группы с зачислениями"""
        client, user = auth_client
        group = enrollment.group
        url = reverse('groups:group-delete', kwargs={'id': group.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить группу с зачислениями' in str(response.data)


# ==================== ENROLLMENT TESTS ====================

@pytest.mark.django_db
class TestEnrollmentListView:
    """Тесты для списка зачислений"""

    def test_list_enrollments_authenticated(self, auth_client, enrollment):
        """Получение списка зачислений авторизованным пользователем"""
        client, user = auth_client
        url = reverse('groups:enrollment-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_enrollments_filter_by_student(self, auth_client, enrollment, student):
        """Фильтрация зачислений по студенту"""
        client, user = auth_client
        url = reverse('groups:enrollment-list')
        
        response = client.get(url, {'student': student.id})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['student']['id'] == str(student.id)

    def test_list_enrollments_unauthenticated(self, api_client):
        """Получение списка зачислений неавторизованным пользователем"""
        url = reverse('groups:enrollment-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestEnrollmentCreateView:
    """Тесты для создания зачисления"""

    def test_create_enrollment_with_custom_price(self, auth_client, student, group):
        """Создание зачисления с кастомной ценой"""
        client, user = auth_client
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
            'custom_price': 4500,
            'contract_status': 'pending'
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert Enrollment.objects.filter(id=response.data['id']).exists()

        enrollment = Enrollment.objects.get(id=response.data['id'])
        assert enrollment.custom_price == 4500
        assert enrollment.locked_price == 4500
        assert enrollment.effective_price == 4500

    def test_create_enrollment_auto_price_from_course(self, auth_client, student, group, course):
        """Создание зачисления с авто-ценой из курса"""
        client, user = auth_client
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert Enrollment.objects.filter(id=response.data['id']).exists()

        enrollment = Enrollment.objects.get(id=response.data['id'])
        # custom_price не указан менеджером = None
        assert enrollment.custom_price is None
        # locked_price зафиксирован из курса
        assert enrollment.locked_price == course.default_price
        # effective_price = locked_price
        assert enrollment.effective_price == course.default_price

    def test_create_enrollment_auto_price_with_group_price(self, auth_client, student, group, course):
        """Создание зачисления с ценой из группы (если есть)"""
        # Устанавливаем цену в группе
        group.default_price = 5500
        group.save()

        client, user = auth_client
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        enrollment = Enrollment.objects.get(id=response.data['id'])
        # custom_price не указан менеджером = None
        assert enrollment.custom_price is None
        # locked_price зафиксирован из группы (group > course)
        assert enrollment.locked_price == group.default_price
        assert enrollment.effective_price == group.default_price

    def test_create_enrollment_only_custom_price(self, auth_client, student, group, course):
        """Создание зачисления только с custom_price"""
        client, user = auth_client
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
            'custom_price': 4000
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        enrollment = Enrollment.objects.get(id=response.data['id'])
        assert enrollment.custom_price == 4000
        assert enrollment.locked_price == 4000  # locked_price = custom_price
        assert enrollment.effective_price == 4000

    def test_create_enrollment_locked_price(self, auth_client, student, group, course):
        """locked_price фиксируется и используется как fallback"""
        # Устанавливаем цену в группе
        group.default_price = 5500
        group.save()

        client, user = auth_client
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(student.id),
            'group_id': str(group.id),
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        enrollment = Enrollment.objects.get(id=response.data['id'])
        # custom_price не указан
        assert enrollment.custom_price is None
        # locked_price зафиксирован из группы
        assert enrollment.locked_price == group.default_price  # 5500
        assert enrollment.effective_price == group.default_price  # 5500

        # Теперь изменим цену группы — effective_price должна измениться
        group.default_price = 9999
        group.save()

        enrollment.refresh_from_db()
        assert enrollment.effective_price == 9999  # group > locked
        assert enrollment.locked_price == 5500  # locked не меняется

        # Если у группы удалить цену — используется locked_price
        group.default_price = None
        group.save()

        enrollment.refresh_from_db()
        assert enrollment.effective_price == 5500  # locked_price как fallback
        assert enrollment.locked_price == 5500

    def test_create_enrollment_duplicate(self, auth_client, enrollment):
        """Попытка создания дублирующегося зачисления"""
        client, user = auth_client
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(enrollment.student.id),
            'group_id': str(enrollment.group.id),
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'group_id' in response.data

    def test_create_enrollment_unauthenticated(self, api_client, student, group):
        """Создание зачисления неавторизованным пользователем"""
        url = reverse('groups:enrollment-create')

        data = {
            'student_id': str(student.id),
            'group_id': str(group.id)
        }

        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestEnrollmentExitView:
    """Тесты для отчисления студента"""

    def test_exit_enrollment(self, auth_client, enrollment):
        """Отчисление студента"""
        client, user = auth_client
        url = reverse('groups:enrollment-exit', kwargs={'id': enrollment.id})
        
        data = {
            'exit_reason': 'financial',
            'exit_comment': 'Не может оплатить обучение'
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        enrollment.refresh_from_db()
        assert enrollment.status == Enrollment.Status.EXPELLED
        assert enrollment.exit_reason == 'financial'

    def test_exit_inactive_enrollment(self, auth_client, enrollment):
        """Попытка отчисления неактивного студента"""
        client, user = auth_client
        enrollment.status = Enrollment.Status.COMPLETED
        enrollment.save()
        
        url = reverse('groups:enrollment-exit', kwargs={'id': enrollment.id})
        response = client.post(url, {'exit_reason': 'other'})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestEnrollmentFreezeView:
    """Тесты для заморозки студента"""

    def test_freeze_enrollment(self, auth_client, enrollment):
        """Заморозка студента"""
        client, user = auth_client
        url = reverse('groups:enrollment-freeze', kwargs={'id': enrollment.id})
        
        data = {
            'freeze_until': str(date.today() + timedelta(days=30))
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        enrollment.refresh_from_db()
        assert enrollment.status == Enrollment.Status.FROZEN
        assert enrollment.freeze_until is not None

    def test_freeze_inactive_enrollment(self, auth_client, enrollment):
        """Попытка заморозки неактивного студента"""
        client, user = auth_client
        enrollment.status = Enrollment.Status.COMPLETED
        enrollment.save()
        
        url = reverse('groups:enrollment-freeze', kwargs={'id': enrollment.id})
        response = client.post(url, {'freeze_until': str(date.today() + timedelta(days=30))})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestEnrollmentTransferView:
    """Тесты для перевода студента"""

    def test_transfer_enrollment(self, auth_client, enrollment, group):
        """Перевод студента в другую группу"""
        client, user = auth_client
        
        # Создаём вторую группу
        from catalog.models import Course, Room
        from people.models import Mentor
        
        course = Course.objects.create(name='Java Developer', category='it', default_price=6000)
        mentor = Mentor.objects.create(full_name='John Doe', phone='+996700111222')
        room = Room.objects.create(name='Room 202', capacity=20)
        
        new_group = Group.objects.create(
            course=course,
            mentor=mentor,
            room=room,
            name='Java Group 1',
            max_students=10,
            started_at=date.today() + timedelta(days=7)
        )
        
        url = reverse('groups:enrollment-transfer', kwargs={'id': enrollment.id})
        
        data = {
            'new_group_id': str(new_group.id)
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Проверяем старое зачисление
        enrollment.refresh_from_db()
        assert enrollment.status == Enrollment.Status.TRANSFERRED
        assert enrollment.transferred_to is not None
        
        # Проверяем новое зачисление
        new_enrollment = enrollment.transferred_to
        assert new_enrollment.group == new_group

    def test_transfer_inactive_enrollment(self, auth_client, enrollment):
        """Попытка перевода неактивного студента"""
        client, user = auth_client
        enrollment.status = Enrollment.Status.COMPLETED
        enrollment.save()

        url = reverse('groups:enrollment-transfer', kwargs={'id': enrollment.id})
        response = client.post(url, {'new_group_id': str(enrollment.group.id)})

        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== FINANCIAL STATISTICS TESTS ====================

@pytest.mark.django_db
class TestEnrollmentFinancialStats:
    """Тесты для финансовой статистики зачисления"""

    def test_get_financial_stats(self, auth_client, enrollment, invoice, user_manager):
        """Получение финансовой статистики зачисления"""
        client, user = auth_client
        url = reverse('groups:enrollment-financial-stats', kwargs={'id': enrollment.id})

        # Создаём платёж
        Payment.objects.create(
            invoice=invoice,
            student=enrollment.student,
            amount=2000,
            paid_at=date.today() - timedelta(days=5),
            accepted_by=user_manager
        )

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
        
        # Проверяем расчёты
        assert data['total_invoiced'] == 5000  # Один счёт на 5000
        assert data['total_paid'] == 2000  # Один платёж на 2000
        assert data['balance'] == 3000  # 5000 - 2000
        assert data['is_overdue'] is True  # Счёт просрочен
        assert data['overdue_days'] == 10  # Просрочен на 10 дней
        assert data['overdue_amount'] == 3000  # Остаток по просроченному счёту

    def test_get_financial_stats_no_invoices(self, auth_client, enrollment):
        """Финансовая статистика без счетов"""
        client, user = auth_client
        url = reverse('groups:enrollment-financial-stats', kwargs={'id': enrollment.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        assert data['total_invoiced'] == 0
        assert data['total_paid'] == 0
        assert data['balance'] == 0
        assert data['is_overdue'] is False
        assert data['overdue_days'] == 0
        assert data['overdue_amount'] == 0

    def test_get_financial_stats_fully_paid(self, auth_client, enrollment, invoice_future, user_manager):
        """Финансовая статистика при полной оплате"""
        client, user = auth_client
        
        # Создаём платёж на полную сумму
        Payment.objects.create(
            invoice=invoice_future,
            student=enrollment.student,
            amount=5000,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        url = reverse('groups:enrollment-financial-stats', kwargs={'id': enrollment.id})
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        assert data['total_invoiced'] == 5000
        assert data['total_paid'] == 5000
        assert data['balance'] == 0
        assert data['is_overdue'] is False
        assert data['overdue_days'] == 0

    def test_get_financial_stats_multiple_invoices(self, auth_client, enrollment, invoice, invoice_future, user_manager):
        """Финансовая статистика с несколькими счетами"""
        client, user = auth_client
        
        # Создаём платёж по первому счёту (просроченному)
        Payment.objects.create(
            invoice=invoice,
            student=enrollment.student,
            amount=2000,
            paid_at=date.today() - timedelta(days=5),
            accepted_by=user_manager
        )
        
        # Создаём ещё один платёж по будущему счёту
        Payment.objects.create(
            invoice=invoice_future,
            student=enrollment.student,
            amount=1000,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        url = reverse('groups:enrollment-financial-stats', kwargs={'id': enrollment.id})
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        assert data['total_invoiced'] == 10000  # 5000 + 5000
        assert data['total_paid'] == 3000  # 2000 + 1000
        assert data['balance'] == 7000
        assert data['is_overdue'] is True  # Первый счёт просрочен
        assert data['overdue_days'] == 10

    def test_get_financial_stats_unauthenticated(self, api_client, enrollment):
        """Получение финансовой статистики неавторизованным пользователем"""
        url = reverse('groups:enrollment-financial-stats', kwargs={'id': enrollment.id})
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_financial_stats_cancelled_invoice(self, auth_client, enrollment, user_manager):
        """Финансовая статистика с отменённым счётом"""
        client, user = auth_client
        
        # Создаём отменённый счёт
        Invoice.objects.create(
            enrollment=enrollment,
            student=enrollment.student,
            type=Invoice.Type.MONTHLY,
            amount=3000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=5),
            is_cancelled=True,
            cancelled_at=date.today(),
            created_by=user_manager
        )
        
        url = reverse('groups:enrollment-financial-stats', kwargs={'id': enrollment.id})
        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        
        # Отменённый счёт не должен учитываться
        assert data['total_invoiced'] == 0
        assert data['is_overdue'] is False


@pytest.mark.django_db
class TestEnrollmentFinancialProperties:
    """Тесты для финансовых свойств модели Enrollment"""

    def test_effective_price_custom_price(self, enrollment):
        """Тест эффективной цены с custom_price"""
        enrollment.custom_price = 4500
        enrollment.save()
        
        assert enrollment.effective_price == 4500

    def test_effective_price_group_price(self, enrollment, group):
        """Тест эффективной цены с ценой группы"""
        enrollment.custom_price = None
        group.default_price = 5500
        group.save()
        
        assert enrollment.effective_price == 5500

    def test_effective_price_course_price(self, enrollment, group, course):
        """Тест эффективной цены с ценой курса"""
        enrollment.custom_price = None
        group.default_price = None
        group.save()
        
        assert enrollment.effective_price == course.default_price


# ==================== SCHEDULE TESTS ====================

@pytest.fixture
def regular_group(course, mentor, room):
    """Создание постоянной группы"""
    return Group.objects.create(
        course=course,
        mentor=mentor,
        room=room,
        name='Python Regular Group',
        group_type=Group.GroupType.REGULAR,
        max_students=12,
        schedule=[{'day': 'monday', 'time': '18:00'}, {'day': 'wednesday', 'time': '18:00'}],
        started_at=date.today()
    )


@pytest.fixture
def individual_group(course, mentor, room):
    """Создание индивидуальной группы"""
    return Group.objects.create(
        course=course,
        mentor=mentor,
        room=room,
        name='Python Individual Group',
        group_type=Group.GroupType.INDIVIDUAL,
        max_students=1,
        schedule=[],
        started_at=date.today()
    )


@pytest.fixture
def schedule_regular(regular_group, user_manager):
    """Создание регулярного расписания"""
    return Schedule.objects.create(
        group=regular_group,
        day_of_week=Schedule.DayOfWeek.MONDAY,
        start_time=datetime.strptime('18:00', '%H:%M').time(),
        end_time=datetime.strptime('20:00', '%H:%M').time(),
        note='Введение в Python',
        is_active=True
    )


@pytest.fixture
def schedule_individual(individual_group, user_manager):
    """Создание индивидуального расписания"""
    return Schedule.objects.create(
        group=individual_group,
        day_of_week=Schedule.DayOfWeek.FRIDAY,
        start_time=datetime.strptime('14:00', '%H:%M').time(),
        end_time=datetime.strptime('16:00', '%H:%M').time(),
        note='Разбор ДЗ',
        valid_until=date.today() + timedelta(days=30),  # Временное расписание
        is_active=True
    )


@pytest.mark.django_db
class TestScheduleListView:
    """Тесты для списка расписаний"""

    def test_list_schedules_authenticated(self, auth_client, schedule_regular):
        """Получение списка расписаний авторизованным пользователем"""
        client, user = auth_client
        url = reverse('groups:schedule-list')

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_schedules_filter_by_group(self, auth_client, schedule_regular, schedule_individual):
        """Фильтрация расписаний по группе"""
        client, user = auth_client
        url = reverse('groups:schedule-list')

        response = client.get(url, {'group': schedule_regular.group.id})

        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['group_id'] == str(schedule_regular.group.id)

    def test_list_schedules_filter_by_day(self, auth_client, schedule_regular, schedule_individual):
        """Фильтрация расписаний по дню недели"""
        client, user = auth_client
        url = reverse('groups:schedule-list')

        response = client.get(url, {'day_of_week': 'monday'})

        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['day_of_week'] == 'monday'

    def test_list_schedules_unauthenticated(self, api_client, schedule_regular):
        """Получение списка расписаний неавторизованным пользователем"""
        url = reverse('groups:schedule-list')
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestScheduleCreateView:
    """Тесты для создания расписания"""

    def test_create_schedule_regular(self, auth_client, regular_group):
        """Создание регулярного расписания"""
        client, user = auth_client
        url = reverse('groups:schedule-create')

        data = {
            'group_id': str(regular_group.id),
            'day_of_week': 'wednesday',
            'start_time': '18:00',
            'end_time': '20:00',
            'note': 'Переменные и типы данных'
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert Schedule.objects.filter(id=response.data['id']).exists()

    def test_create_schedule_multiple_days(self, auth_client, regular_group):
        """Создание расписания с несколькими днями"""
        client, user = auth_client
        url = reverse('groups:schedule-create')

        data = {
            'group_id': str(regular_group.id),
            'days_of_week': ['monday', 'wednesday', 'friday'],
            'start_time': '18:00',
            'end_time': '20:00',
            'note': 'Основное расписание'
        }

        response = client.post(url, data, format='json')

        # Если ошибка, выводим детали
        if response.status_code != 201:
            print(f"Error response: {response.data}")

        assert response.status_code == status.HTTP_201_CREATED
        # Должно создаться 3 записи
        assert Schedule.objects.filter(
            group=regular_group,
            start_time=datetime.strptime('18:00', '%H:%M').time(),
            end_time=datetime.strptime('20:00', '%H:%M').time()
        ).count() >= 3

    def test_create_schedule_with_valid_until(self, auth_client, regular_group):
        """Создание временного расписания"""
        client, user = auth_client
        url = reverse('groups:schedule-create')

        data = {
            'group_id': str(regular_group.id),
            'day_of_week': 'saturday',
            'start_time': '14:00',
            'end_time': '16:00',
            'valid_until': str(date.today() + timedelta(days=60)),
            'note': 'Временная группа'
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert Schedule.objects.filter(id=response.data['id']).exists()

    def test_create_schedule_invalid_time(self, auth_client, regular_group):
        """Создание расписания с некорректным временем"""
        client, user = auth_client
        url = reverse('groups:schedule-create')

        data = {
            'group_id': str(regular_group.id),
            'day_of_week': 'monday',
            'start_time': '18:00',
            'end_time': '17:00',  # Раньше начала
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'end_time' in response.data

    def test_create_schedule_no_day(self, auth_client, regular_group):
        """Создание расписания без дня недели"""
        client, user = auth_client
        url = reverse('groups:schedule-create')

        data = {
            'group_id': str(regular_group.id),
            'start_time': '18:00',
            'end_time': '20:00'
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'day_of_week' in response.data

    def test_create_schedule_unauthenticated(self, api_client, regular_group):
        """Создание расписания неавторизованным пользователем"""
        url = reverse('groups:schedule-create')

        data = {
            'group_id': str(regular_group.id),
            'day_of_week': 'monday',
            'start_time': '18:00',
            'end_time': '20:00'
        }

        response = api_client.post(url, data, format='json')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestScheduleDetailView:
    """Тесты для детального просмотра расписания"""

    def test_get_schedule_detail(self, auth_client, schedule_regular):
        """Получение детальной информации о расписании"""
        client, user = auth_client
        url = reverse('groups:schedule-detail', kwargs={'id': schedule_regular.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(schedule_regular.id)
        assert 'duration_minutes' in response.data
        assert response.data['duration_minutes'] == 120  # 2 часа
        assert 'is_valid' in response.data
        assert response.data['is_valid'] is True

    def test_get_schedule_unauthenticated(self, api_client, schedule_regular):
        """Получение расписания неавторизованным пользователем"""
        url = reverse('groups:schedule-detail', kwargs={'id': schedule_regular.id})
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestScheduleUpdateView:
    """Тесты для обновления расписания"""

    def test_update_schedule_time(self, auth_client, schedule_regular):
        """Обновление времени расписания"""
        client, user = auth_client
        url = reverse('groups:schedule-update', kwargs={'id': schedule_regular.id})

        data = {
            'start_time': '19:00',
            'end_time': '21:00'
        }

        response = client.patch(url, data, format='json')

        assert response.status_code == status.HTTP_200_OK
        schedule_regular.refresh_from_db()
        assert str(schedule_regular.start_time) == '19:00:00'
        assert str(schedule_regular.end_time) == '21:00:00'

    def test_update_schedule_invalid_time(self, auth_client, schedule_regular):
        """Обновление с некорректным временем"""
        client, user = auth_client
        url = reverse('groups:schedule-update', kwargs={'id': schedule_regular.id})

        data = {
            'start_time': '20:00',
            'end_time': '19:00'  # Раньше начала
        }

        response = client.patch(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'end_time' in response.data


@pytest.mark.django_db
class TestGroupScheduleView:
    """Тесты для расписания группы"""

    def test_get_group_schedule(self, auth_client, schedule_regular):
        """Получение расписания группы"""
        client, user = auth_client
        url = reverse('groups:group-schedule', kwargs={'group_id': schedule_regular.group.id})

        response = client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1

    def test_get_group_schedule_filter_active(self, auth_client, schedule_regular):
        """Фильтрация расписания группы по активности"""
        client, user = auth_client
        url = reverse('groups:group-schedule', kwargs={'group_id': schedule_regular.group.id})

        response = client.get(url, {'is_active': 'true'})

        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestGroupType:
    """Тесты для типов групп"""

    def test_create_regular_group(self, auth_client, course, mentor, room):
        """Создание постоянной группы"""
        client, user = auth_client
        url = reverse('groups:group-create')

        data = {
            'name': 'Regular Group',
            'course_id': str(course.id),
            'mentor_id': str(mentor.id),
            'room_id': str(room.id),
            'group_type': 'regular',
            'max_students': 12,
            'schedule': [{'day': 'monday', 'time': '18:00'}],
            'started_at': str(date.today())
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['group_type'] == 'regular'

    def test_create_individual_group(self, auth_client, course, mentor, room):
        """Создание индивидуальной группы"""
        client, user = auth_client
        url = reverse('groups:group-create')

        data = {
            'name': 'Individual Group',
            'course_id': str(course.id),
            'mentor_id': str(mentor.id),
            'room_id': str(room.id),
            'group_type': 'individual',
            'max_students': 1,
            'schedule': [],
            'started_at': str(date.today())
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['group_type'] == 'individual'

    def test_create_individual_group_max_students_error(self, auth_client, course, mentor, room):
        """Ошибка при создании индивидуальной группы с max_students > 1"""
        client, user = auth_client
        url = reverse('groups:group-create')

        data = {
            'name': 'Individual Group Error',
            'course_id': str(course.id),
            'mentor_id': str(mentor.id),
            'room_id': str(room.id),
            'group_type': 'individual',
            'max_students': 5,  # Ошибка
            'started_at': str(date.today())
        }

        response = client.post(url, data, format='json')

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'max_students' in response.data
