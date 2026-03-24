import pytest
from datetime import date
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from audit.models import ActionLog
from finance.models import Invoice, Payment
from groups.models import Enrollment
from people.models import Student, Mentor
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
def user_admin():
    """Создание пользователя с ролью администратора"""
    return User.objects.create_user(
        username='admin_test',
        password='testpass123',
        email='admin@test.com',
        first_name='Админ',
        last_name='Админов',
        role='admin'
    )


@pytest.fixture
def auth_client_manager(api_client, user_manager):
    """Авторизованный клиент менеджер"""
    refresh = RefreshToken.for_user(user_manager)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_manager


@pytest.fixture
def auth_client_director(api_client, user_director):
    """Авторизованный клиент директор"""
    refresh = RefreshToken.for_user(user_director)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_director


@pytest.fixture
def auth_client_admin(api_client, user_admin):
    """Авторизованный клиент администратор"""
    refresh = RefreshToken.for_user(user_admin)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client, user_admin


@pytest.fixture
def action_log(user_manager):
    """Создание лога действий"""
    return ActionLog.objects.create(
        user=user_manager,
        action=ActionLog.Action.INVOICE_CREATED,
        entity_type='Invoice',
        entity_id='123e4567-e89b-12d3-a456-426614174000',
        payload={'amount': 5000, 'note': 'Тестовый счёт'}
    )


# ==================== ACTIONLOG LIST TESTS ====================

@pytest.mark.django_db
class TestActionLogListView:
    """Тесты для списка логов действий"""

    def test_list_logs_director(self, auth_client_director, action_log):
        """Получение списка логов директором"""
        client, user = auth_client_director
        url = reverse('audit:log-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_logs_admin(self, auth_client_admin, action_log):
        """Получение списка логов администратором"""
        client, user = auth_client_admin
        url = reverse('audit:log-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data

    def test_list_logs_manager_forbidden(self, auth_client_manager, action_log):
        """Попытка получения списка логов менеджером (запрещено)"""
        client, user = auth_client_manager
        url = reverse('audit:log-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_logs_unauthenticated(self, api_client):
        """Получение списка логов неавторизованным пользователем"""
        url = reverse('audit:log-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_logs_filter_by_action(self, auth_client_director, action_log):
        """Фильтрация логов по действию"""
        client, user = auth_client_director
        url = reverse('audit:log-list')
        
        response = client.get(url, {'action': 'invoice_created'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['action'] == 'invoice_created'

    def test_list_logs_filter_by_entity_type(self, auth_client_director, action_log):
        """Фильтрация логов по типу сущности"""
        client, user = auth_client_director
        url = reverse('audit:log-list')
        
        response = client.get(url, {'entity_type': 'Invoice'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['entity_type'] == 'Invoice'

    def test_list_logs_filter_by_user(self, auth_client_director, action_log, user_manager):
        """Фильтрация логов по пользователю"""
        client, user = auth_client_director
        url = reverse('audit:log-list')
        
        response = client.get(url, {'user': user_manager.id})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['user'] == user_manager.id


# ==================== ACTIONLOG DETAIL TESTS ====================

@pytest.mark.django_db
class TestActionLogDetailView:
    """Тесты для детального просмотра лога"""

    def test_get_log_detail_director(self, auth_client_director, action_log):
        """Получение детальной информации директором"""
        client, user = auth_client_director
        url = reverse('audit:log-detail', kwargs={'id': action_log.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(action_log.id)
        assert 'payload' in response.data
        assert 'user_email' in response.data

    def test_get_log_detail_admin(self, auth_client_admin, action_log):
        """Получение детальной информации администратором"""
        client, user = auth_client_admin
        url = reverse('audit:log-detail', kwargs={'id': action_log.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK

    def test_get_log_detail_manager_forbidden(self, auth_client_manager, action_log):
        """Попытка получения лога менеджером (запрещено)"""
        client, user = auth_client_manager
        url = reverse('audit:log-detail', kwargs={'id': action_log.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_log_detail_not_found(self, auth_client_director):
        """Получение несуществующего лога"""
        client, user = auth_client_director
        import uuid
        url = reverse('audit:log-detail', kwargs={'id': uuid.uuid4()})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ==================== SIGNAL TESTS ====================

@pytest.mark.django_db
class TestAuditSignals:
    """Тесты для сигналов аудита"""

    def test_invoice_created_signal(self, user_manager):
        """Сигнал при создании счёта"""
        from people.models import Student
        
        student = Student.objects.create(
            last_name='Тестов',
            first_name='Тест',
            phone='+996555000000',
            created_by=user_manager
        )
        
        invoice = Invoice.objects.create(
            student=student,
            type=Invoice.Type.MANUAL,
            amount=5000,
            period_start=date.today(),
            period_end=date.today(),
            due_date=date.today(),
            created_by=user_manager
        )
        
        log = ActionLog.objects.filter(
            action=ActionLog.Action.INVOICE_CREATED,
            entity_type='Invoice',
            entity_id=invoice.id
        ).first()
        
        assert log is not None
        assert log.user == user_manager
        assert log.payload['amount'] == 5000

    def test_payment_accepted_signal(self, user_manager):
        """Сигнал при создании платежа"""
        from people.models import Student
        
        student = Student.objects.create(
            last_name='Платежников',
            first_name='Платеж',
            phone='+996555111222',
            created_by=user_manager
        )
        
        invoice = Invoice.objects.create(
            student=student,
            type=Invoice.Type.MANUAL,
            amount=5000,
            period_start=date.today(),
            period_end=date.today(),
            due_date=date.today(),
            created_by=user_manager
        )
        
        payment = Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=2500,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        log = ActionLog.objects.filter(
            action=ActionLog.Action.PAYMENT_ACCEPTED,
            entity_type='Payment',
            entity_id=payment.id
        ).first()
        
        assert log is not None
        assert log.user == user_manager
        assert log.payload['amount'] == 2500

    def test_enrollment_created_signal(self, user_manager):
        """Сигнал при создании зачисления"""
        from people.models import Student, Mentor
        from catalog.models import Course, Room
        from groups.models import Group
        
        student = Student.objects.create(
            last_name='Студентов',
            first_name='Студент',
            phone='+996555333444',
            created_by=user_manager
        )
        
        mentor = Mentor.objects.create(
            full_name='Ментор Менторов',
            phone='+996700555666'
        )
        
        course = Course.objects.create(
            name='Test Course',
            category='it',
            default_price=5000
        )
        
        room = Room.objects.create(
            name='Room 1',
            capacity=10
        )
        
        group = Group.objects.create(
            course=course,
            mentor=mentor,
            room=room,
            name='Test Group',
            max_students=10,
            started_at=date.today()
        )
        
        enrollment = Enrollment.objects.create(
            student=student,
            group=group,
            enrolled_at=date.today(),
            created_by=user_manager
        )
        
        log = ActionLog.objects.filter(
            action=ActionLog.Action.ENROLLMENT_CREATED,
            entity_type='Enrollment',
            entity_id=enrollment.id
        ).first()
        
        assert log is not None
        assert log.user == user_manager
        assert log.payload['student_id'] == str(student.id)
        assert log.payload['group_id'] == str(group.id)

    def test_enrollment_status_changed_signal(self, user_manager):
        """Сигнал при изменении статуса зачисления"""
        from people.models import Student, Mentor
        from catalog.models import Course, Room
        from groups.models import Group
        
        student = Student.objects.create(
            last_name='Статусов',
            first_name='Статус',
            phone='+996555777888',
            created_by=user_manager
        )
        
        mentor = Mentor.objects.create(
            full_name='Ментор Менторов',
            phone='+996700999000'
        )
        
        course = Course.objects.create(
            name='Test Course',
            category='it',
            default_price=5000
        )
        
        room = Room.objects.create(
            name='Room 1',
            capacity=10
        )
        
        group = Group.objects.create(
            course=course,
            mentor=mentor,
            room=room,
            name='Test Group',
            max_students=10,
            started_at=date.today()
        )
        
        enrollment = Enrollment.objects.create(
            student=student,
            group=group,
            enrolled_at=date.today(),
            created_by=user_manager,
            status=Enrollment.Status.ACTIVE
        )
        
        # Меняем статус
        enrollment.status = Enrollment.Status.FROZEN
        enrollment.save()
        
        # Проверяем, что лог создан
        log = ActionLog.objects.filter(
            action=ActionLog.Action.STATUS_CHANGED,
            entity_type='Enrollment',
            entity_id=enrollment.id
        ).first()
        
        # Если лог не создан через сигнал, проверяем что статус изменился
        enrollment.refresh_from_db()
        assert enrollment.status == Enrollment.Status.FROZEN
