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
from finance.models import Invoice, Payment, Expense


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
def auth_client(api_client, user_manager):
    """Авторизованный клиент"""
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
def student():
    """Создание студента"""
    return Student.objects.create(
        last_name='Иванов',
        first_name='Иван',
        phone='+996555123456',
        birth_date=date(2000, 5, 15),
        created_by=User.objects.first() or User.objects.create_user('temp', 'temp@test.com', 'temp')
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
def invoice(student, enrollment, user_manager):
    """Создание счёта"""
    return Invoice.objects.create(
        enrollment=enrollment,
        student=student,
        type=Invoice.Type.MONTHLY,
        amount=5000,
        period_start=date.today() - timedelta(days=15),
        period_end=date.today() + timedelta(days=15),
        due_date=date.today() + timedelta(days=5),
        created_by=user_manager
    )


@pytest.fixture
def payment(invoice, student, user_manager):
    """Создание платежа"""
    return Payment.objects.create(
        invoice=invoice,
        student=student,
        amount=2500,
        paid_at=date.today(),
        accepted_by=user_manager
    )


@pytest.fixture
def expense(user_manager):
    """Создание расхода"""
    return Expense.objects.create(
        category=Expense.Category.RENT,
        amount=30000,
        description='Аренда офиса',
        expense_date=date.today(),
        created_by=user_manager
    )


# ==================== INVOICE TESTS ====================

@pytest.mark.django_db
class TestInvoiceListView:
    """Тесты для списка счетов"""

    def test_list_invoices_authenticated(self, auth_client, invoice):
        """Получение списка счетов авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:invoice-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_invoices_filter_by_student(self, auth_client, invoice, student):
        """Фильтрация счетов по студенту"""
        client, user = auth_client
        url = reverse('finance:invoice-list')
        
        response = client.get(url, {'student': student.id})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['student']['id'] == str(student.id)

    def test_list_invoices_unauthenticated(self, api_client):
        """Получение списка счетов неавторизованным пользователем"""
        url = reverse('finance:invoice-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestInvoiceCreateView:
    """Тесты для создания счёта"""

    def test_create_invoice_authenticated(self, auth_client, student, enrollment):
        """Создание счёта авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:invoice-create')
        
        data = {
            'enrollment_id': str(enrollment.id),
            'student_id': str(student.id),
            'type': 'monthly',
            'amount': 5000,
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10)),
            'note': 'Оплата за месяц'
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Invoice.objects.filter(id=response.data['id']).exists()

    def test_create_invoice_invalid_dates(self, auth_client, student, enrollment):
        """Создание счёта с невалидными датами"""
        client, user = auth_client
        url = reverse('finance:invoice-create')
        
        data = {
            'enrollment_id': str(enrollment.id),
            'student_id': str(student.id),
            'type': 'monthly',
            'amount': 5000,
            'period_start': str(date.today() + timedelta(days=30)),
            'period_end': str(date.today()),  # Раньше period_start
            'due_date': str(date.today() + timedelta(days=10))
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'period_start' in response.data

    def test_create_invoice_unauthenticated(self, api_client, student):
        """Создание счёта неавторизованным пользователем"""
        url = reverse('finance:invoice-create')
        
        data = {
            'student_id': str(student.id),
            'type': 'manual',
            'amount': 1000,
            'period_start': str(date.today()),
            'period_end': str(date.today() + timedelta(days=30)),
            'due_date': str(date.today() + timedelta(days=10))
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestInvoiceDetailView:
    """Тесты для детального просмотра счёта"""

    def test_get_invoice_detail(self, auth_client, invoice):
        """Получение детальной информации о счёте"""
        client, user = auth_client
        url = reverse('finance:invoice-detail', kwargs={'id': invoice.id})
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == str(invoice.id)
        assert 'status' in response.data
        assert 'paid_amount' in response.data
        assert 'remaining' in response.data

    def test_get_invoice_unauthenticated(self, api_client, invoice):
        """Получение счёта неавторизованным пользователем"""
        url = reverse('finance:invoice-detail', kwargs={'id': invoice.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestInvoiceDeleteView:
    """Тесты для удаления счёта"""

    def test_delete_invoice_without_payments(self, auth_client, invoice):
        """Удаление счёта без платежей"""
        client, user = auth_client
        url = reverse('finance:invoice-delete', kwargs={'id': invoice.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Invoice.objects.filter(id=invoice.id).exists()

    def test_delete_invoice_with_payments(self, auth_client, payment):
        """Попытка удаления счёта с платежами"""
        client, user = auth_client
        invoice = payment.invoice
        url = reverse('finance:invoice-delete', kwargs={'id': invoice.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Нельзя удалить счёт с платежами' in str(response.data)


@pytest.mark.django_db
class TestInvoiceCancelView:
    """Тесты для отмены счёта"""

    def test_cancel_invoice(self, auth_client, invoice):
        """Отмена счёта"""
        client, user = auth_client
        url = reverse('finance:invoice-cancel', kwargs={'id': invoice.id})
        
        response = client.post(url, {'cancellation_note': 'Клиент отказался'})
        
        assert response.status_code == status.HTTP_200_OK
        invoice.refresh_from_db()
        assert invoice.is_cancelled is True

    def test_cancel_already_cancelled_invoice(self, auth_client, invoice):
        """Повторная отмена уже отменённого счёта"""
        client, user = auth_client
        invoice.is_cancelled = True
        invoice.save()
        
        url = reverse('finance:invoice-cancel', kwargs={'id': invoice.id})
        response = client.post(url, {})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==================== PAYMENT TESTS ====================

@pytest.mark.django_db
class TestPaymentListView:
    """Тесты для списка платежей"""

    def test_list_payments_authenticated(self, auth_client, payment):
        """Получение списка платежей авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:payment-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_payments_unauthenticated(self, api_client):
        """Получение списка платежей неавторизованным пользователем"""
        url = reverse('finance:payment-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestPaymentCreateView:
    """Тесты для создания платежа"""

    def test_create_payment_authenticated(self, auth_client, invoice, student):
        """Создание платежа авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:payment-create')
        
        data = {
            'invoice_id': str(invoice.id),
            'student_id': str(student.id),
            'amount': 2000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Payment.objects.filter(id=response.data['id']).exists()

    def test_create_payment_exceeds_remaining(self, auth_client, invoice, student):
        """Создание платежа, превышающего остаток"""
        client, user = auth_client
        url = reverse('finance:payment-create')
        
        data = {
            'invoice_id': str(invoice.id),
            'student_id': str(student.id),
            'amount': 100000,  # Больше остатка
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'amount' in response.data

    def test_create_payment_for_cancelled_invoice(self, auth_client, invoice, student):
        """Создание платежа для отменённого счёта"""
        client, user = auth_client
        invoice.is_cancelled = True
        invoice.save()
        
        url = reverse('finance:payment-create')
        data = {
            'invoice_id': str(invoice.id),
            'student_id': str(student.id),
            'amount': 1000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestPaymentRequestCancelView:
    """Тесты для запроса аннулирования платежа"""

    def test_request_cancel_payment(self, auth_client, payment):
        """Запрос аннулирования платежа"""
        client, user = auth_client
        url = reverse('finance:payment-request-cancel', kwargs={'id': payment.id})
        
        response = client.post(url, {'cancellation_note': 'Ошибка в платёже'})
        
        assert response.status_code == status.HTTP_200_OK
        payment.refresh_from_db()
        assert payment.cancellation_status == Payment.CancellationStatus.REQUESTED

    def test_request_cancel_already_confirmed(self, auth_client, payment):
        """Запрос аннулирования уже подтверждённого платежа"""
        client, user = auth_client
        payment.cancellation_status = Payment.CancellationStatus.CONFIRMED
        payment.save()
        
        url = reverse('finance:payment-request-cancel', kwargs={'id': payment.id})
        response = client.post(url, {})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestPaymentConfirmCancelView:
    """Тесты для подтверждения аннулирования платежа"""

    def test_confirm_cancel_payment_director(self, auth_client_director, payment):
        """Подтверждение аннулирования директором"""
        client, user = auth_client_director
        # Сначала запрос
        payment.cancellation_status = Payment.CancellationStatus.REQUESTED
        payment.save()
        
        url = reverse('finance:payment-confirm-cancel', kwargs={'id': payment.id})
        response = client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        payment.refresh_from_db()
        assert payment.cancellation_status == Payment.CancellationStatus.CONFIRMED

    def test_confirm_cancel_payment_manager(self, auth_client, payment):
        """Попытка подтверждения аннулирования менеджером"""
        client, user = auth_client
        payment.cancellation_status = Payment.CancellationStatus.REQUESTED
        payment.save()
        
        url = reverse('finance:payment-confirm-cancel', kwargs={'id': payment.id})
        response = client.post(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ==================== EXPENSE TESTS ====================

@pytest.mark.django_db
class TestExpenseListView:
    """Тесты для списка расходов"""

    def test_list_expenses_authenticated(self, auth_client, expense):
        """Получение списка расходов авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:expense-list')
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data
        assert len(response.data['results']) >= 1

    def test_list_expenses_filter_by_category(self, auth_client, expense):
        """Фильтрация расходов по категории"""
        client, user = auth_client
        url = reverse('finance:expense-list')
        
        response = client.get(url, {'category': 'rent'})
        
        assert response.status_code == status.HTTP_200_OK
        for item in response.data['results']:
            assert item['category'] == 'rent'

    def test_list_expenses_unauthenticated(self, api_client):
        """Получение списка расходов неавторизованным пользователем"""
        url = reverse('finance:expense-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestExpenseCreateView:
    """Тесты для создания расхода"""

    def test_create_expense_authenticated(self, auth_client):
        """Создание расхода авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:expense-create')
        
        data = {
            'category': 'utility',
            'amount': 5000,
            'description': 'Коммунальные услуги',
            'expense_date': str(date.today())
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Expense.objects.filter(id=response.data['id']).exists()

    def test_create_expense_invalid_amount(self, auth_client):
        """Создание расхода с невалидной суммой"""
        client, user = auth_client
        url = reverse('finance:expense-create')
        
        data = {
            'category': 'other',
            'amount': -100,
            'expense_date': str(date.today())
        }
        
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'amount' in response.data


@pytest.mark.django_db
class TestExpenseDeleteView:
    """Тесты для удаления расхода"""

    def test_delete_expense_authenticated(self, auth_client, expense):
        """Удаление расхода авторизованным пользователем"""
        client, user = auth_client
        url = reverse('finance:expense-delete', kwargs={'id': expense.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Expense.objects.filter(id=expense.id).exists()


# ==================== FINANCE STATS TESTS ====================

@pytest.mark.django_db
class TestFinanceStatsView:
    """Тесты для финансовой статистики"""

    def test_get_stats(self, auth_client, invoice, payment, expense):
        """Получение финансовой статистики"""
        client, user = auth_client
        url = reverse('finance:finance-stats')
        
        response = client.get(url, {
            'date_from': str(date.today() - timedelta(days=30)),
            'date_to': str(date.today() + timedelta(days=30))
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_invoices' in response.data
        assert 'total_paid' in response.data
        assert 'total_expenses' in response.data
        assert 'net_profit' in response.data

    def test_get_stats_missing_params(self, auth_client):
        """Получение статистики без обязательных параметров"""
        client, user = auth_client
        url = reverse('finance:finance-stats')
        
        response = client.get(url, {})
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_get_stats_unauthenticated(self, api_client):
        """Получение статистики неавторизованным пользователем"""
        url = reverse('finance:finance-stats')
        
        response = api_client.get(url, {
            'date_from': str(date.today() - timedelta(days=30)),
            'date_to': str(date.today() + timedelta(days=30))
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
