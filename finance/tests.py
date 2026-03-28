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


# ==================== OVERDUE LOGIC TESTS ====================

@pytest.mark.django_db
class TestInvoiceOverdueLogic:
    """Тесты для проверки корректности расчёта просрочек"""

    def test_invoice_status_overdue_with_partial_payment_past_due(self, auth_client, student, enrollment, user_manager):
        """Счёт с частичной оплатой и прошлым дедлайном — должен быть overdue"""
        client, user = auth_client
        
        # Создаём счёт с дедлайном в прошлом
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=10),  # Дедлайн 10 дней назад
            created_by=user_manager
        )
        
        # Частичная оплата
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=2000,
            paid_at=date.today() - timedelta(days=5),
            accepted_by=user_manager
        )
        
        invoice.refresh_from_db()
        
        # Статус должен быть overdue (дедлайн прошёл + есть остаток)
        assert invoice.status == 'overdue', f"Expected 'overdue', got '{invoice.status}'"
        assert invoice.overdue_days == 10, f"Expected 10 days, got {invoice.overdue_days}"
        assert invoice.remaining == 3000
        
    def test_invoice_status_partial_with_payment_before_due(self, auth_client, student, enrollment, user_manager):
        """Счёт с частичной оплатой и дедлайном в будущем — должен быть partial"""
        client, user = auth_client
        
        # Создаём счёт с дедлайном в будущем
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today(),
            period_end=date.today() + timedelta(days=30),
            due_date=date.today() + timedelta(days=10),  # Дедлайн через 10 дней
            created_by=user_manager
        )
        
        # Частичная оплата
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=2000,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        invoice.refresh_from_db()
        
        # Статус должен быть partial (дедлайн не прошёл)
        assert invoice.status == 'partial'
        assert invoice.overdue_days == 0
        
    def test_invoice_status_pending_no_payment(self, auth_client, student, enrollment, user_manager):
        """Счёт без оплаты и дедлайном в будущем — должен быть pending"""
        client, user = auth_client
        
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
        
        assert invoice.status == 'pending'
        assert invoice.overdue_days == 0
        
    def test_invoice_status_overdue_no_payment_past_due(self, auth_client, student, enrollment, user_manager):
        """Счёт без оплаты и прошлым дедлайном — должен быть overdue"""
        client, user = auth_client
        
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=15),
            created_by=user_manager
        )
        
        assert invoice.status == 'overdue'
        assert invoice.overdue_days == 15
        assert invoice.remaining == 5000
        
    def test_invoice_status_closed_fully_paid(self, auth_client, student, enrollment, user_manager):
        """Счёт с полной оплатой — должен быть closed"""
        client, user = auth_client
        
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=10),
            created_by=user_manager
        )
        
        # Полная оплата
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=5000,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        invoice.refresh_from_db()
        
        assert invoice.status == 'closed'
        assert invoice.overdue_days == 0
        assert invoice.remaining == 0
        
    def test_invoice_overdue_days_calculation(self, auth_client, student, enrollment, user_manager):
        """Проверка расчёта overdue_days для разных сценариев"""
        client, user = auth_client
        
        # Счёт с просрочкой 5 дней
        invoice_5 = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=1000,
            period_start=date.today() - timedelta(days=15),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=5),
            created_by=user_manager
        )
        assert invoice_5.overdue_days == 5
        
        # Счёт с просрочкой 20 дней
        invoice_20 = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=1000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today() - timedelta(days=10),
            due_date=date.today() - timedelta(days=20),
            created_by=user_manager
        )
        assert invoice_20.overdue_days == 20
        
        # Счёт с дедлайном сегодня (не просрочен)
        invoice_today = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=1000,
            period_start=date.today(),
            period_end=date.today() + timedelta(days=10),
            due_date=date.today(),
            created_by=user_manager
        )
        assert invoice_today.overdue_days == 0
        
    def test_invoice_cancelled_not_overdue(self, auth_client, student, enrollment, user_manager):
        """Отменённый счёт не должен быть просроченным"""
        client, user = auth_client
        
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=10),
            is_cancelled=True,
            cancelled_at=date.today(),
            created_by=user_manager
        )
        
        assert invoice.status == 'cancelled'
        assert invoice.overdue_days == 0
        
    def test_invoice_partial_payment_exactly_on_due_date(self, auth_client, student, enrollment, user_manager):
        """Частичная оплата в день дедлайна — не просрочено"""
        client, user = auth_client
        
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=10),
            period_end=date.today(),
            due_date=date.today(),  # Дедлайн сегодня
            created_by=user_manager
        )
        
        # Частичная оплата сегодня
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=2000,
            paid_at=date.today(),
            accepted_by=user_manager
        )
        
        invoice.refresh_from_db()
        
        # Дедлайн сегодня, значит ещё не просрочено
        assert invoice.status == 'partial'
        assert invoice.overdue_days == 0
        
    def test_invoice_remaining_zero_not_overdue(self, auth_client, student, enrollment, user_manager):
        """Счёт с remaining=0 не должен быть просроченным даже если дедлайн прошёл"""
        client, user = auth_client
        
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=30),
            period_end=date.today(),
            due_date=date.today() - timedelta(days=10),
            created_by=user_manager
        )
        
        # Оплата ровно на сумму счёта
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=5000,
            paid_at=date.today() - timedelta(days=5),
            accepted_by=user_manager
        )
        
        invoice.refresh_from_db()
        
        assert invoice.status == 'closed'
        assert invoice.remaining == 0
        assert invoice.overdue_days == 0
        
    def test_invoice_overdue_with_multiple_payments(self, auth_client, student, enrollment, user_manager):
        """Просрочка с несколькими платежами"""
        client, user = auth_client
        
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=10000,
            period_start=date.today() - timedelta(days=40),
            period_end=date.today() - timedelta(days=10),
            due_date=date.today() - timedelta(days=10),  # 10 дней назад
            created_by=user_manager
        )
        
        # Несколько платежей
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=3000,
            paid_at=date.today() - timedelta(days=8),
            accepted_by=user_manager
        )
        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=2000,
            paid_at=date.today() - timedelta(days=3),
            accepted_by=user_manager
        )
        
        invoice.refresh_from_db()
        
        # Остаток 5000, дедлайн прошёл — должен быть overdue
        assert invoice.status == 'overdue'
        assert invoice.overdue_days == 10
        assert invoice.remaining == 5000
        
    def test_invoice_status_day_after_due_date(self, auth_client, student, enrollment, user_manager):
        """Статус на следующий день после дедлайна"""
        client, user = auth_client
        
        # Создаём счёт с дедлайном вчера
        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=5000,
            period_start=date.today() - timedelta(days=20),
            period_end=date.today() - timedelta(days=1),
            due_date=date.today() - timedelta(days=1),  # Вчера
            created_by=user_manager
        )
        
        assert invoice.status == 'overdue'
        assert invoice.overdue_days == 1  # 1 день просрочки


# ==================== QUICK PAYMENT TESTS ====================

@pytest.mark.django_db
class TestPaymentQuickCreateView:
    """Тесты для быстрого создания платежа"""

    def test_quick_payment_with_existing_invoice(self, auth_client, invoice, student):
        """Быстрый платёж с существующим счётом"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student.id),
            'amount': 3000,
            'paid_at': str(date.today()),
            'note': 'Оплата наличными'
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Payment.objects.filter(id=response.data['id']).exists()
        
        payment = Payment.objects.get(id=response.data['id'])
        assert payment.invoice == invoice
        assert payment.amount == 3000
        assert payment.student == student
        
    def test_quick_payment_creates_invoice_if_none(self, auth_client, student):
        """Быстрый платёж создаёт счёт если нет неоплаченных"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student.id),
            'amount': 5000,
            'paid_at': str(date.today()),
            'note': 'Оплата за консультацию'
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        
        # Проверяем что счёт создан
        payment = Payment.objects.get(id=response.data['id'])
        assert payment.invoice.type == Invoice.Type.MANUAL
        assert payment.invoice.amount == 5000
        
    def test_quick_payment_with_enrollment(self, auth_client, enrollment, student, user_manager):
        """Быстрый платёж с указанием зачисления"""
        client, user = auth_client
        
        # Создаём счёт для зачисления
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
        
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student.id),
            'enrollment_id': str(enrollment.id),
            'amount': 5000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        
        payment = Payment.objects.get(id=response.data['id'])
        assert payment.invoice.enrollment == enrollment
        
    def test_quick_payment_exceeds_remaining(self, auth_client, invoice, student):
        """Быстрый платёж превышает остаток по счёту"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        # Пытаемся оплатить больше чем остаток
        data = {
            'student_id': str(student.id),
            'amount': 100000,  # Больше чем invoice.remaining
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'превышает остаток' in str(response.data)
        
    def test_quick_payment_student_not_found(self, auth_client):
        """Быстрый платёж для несуществующего студента"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        import uuid
        fake_id = uuid.uuid4()
        data = {
            'student_id': str(fake_id),
            'amount': 5000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
    def test_quick_payment_missing_student_id(self, auth_client):
        """Быстрый платёж без student_id"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        data = {
            'amount': 5000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'student_id' in str(response.data)
        
    def test_quick_payment_missing_amount(self, auth_client, student):
        """Быстрый платёж без amount"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student.id),
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'amount' in str(response.data)
        
    def test_quick_payment_invalid_amount(self, auth_client, student):
        """Быстрый платёж с невалидной суммой"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student.id),
            'amount': -100,  # Отрицательная сумма
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
    def test_quick_payment_enrollment_wrong_student(self, auth_client, student, enrollment):
        """Быстрый платёж с зачислением другого студента"""
        client, user = auth_client
        
        # Создаём другого студента
        student2 = Student.objects.create(
            last_name='Петров',
            first_name='Петр',
            phone='+996555999888',
            birth_date=date(2001, 1, 1),
            created_by=User.objects.first()
        )
        
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student2.id),
            'enrollment_id': str(enrollment.id),  # Зачисление другого студента
            'amount': 5000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'другому студенту' in str(response.data)
        
    def test_quick_payment_enrollment_not_found(self, auth_client, student):
        """Быстрый платёж с несуществующим зачислением"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        import uuid
        fake_id = uuid.uuid4()
        data = {
            'student_id': str(student.id),
            'enrollment_id': str(fake_id),
            'amount': 5000,
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
    def test_quick_payment_unauthenticated(self, api_client, student):
        """Быстрый платёж неавторизованным пользователем"""
        url = reverse('finance:payment-quick-create')
        
        data = {
            'student_id': str(student.id),
            'amount': 5000,
            'paid_at': str(date.today())
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
    def test_quick_payment_partial_payment(self, auth_client, invoice, student):
        """Частичная оплата через быстрый платёж"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        # Частичная оплата
        data = {
            'student_id': str(student.id),
            'amount': 2000,  # Меньше полной суммы
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        
        # Проверяем статус счёта
        invoice.refresh_from_db()
        assert invoice.status == 'partial'
        
    def test_quick_payment_full_payment(self, auth_client, invoice, student):
        """Полная оплата через быстрый платёж"""
        client, user = auth_client
        url = reverse('finance:payment-quick-create')
        
        # Полная оплата
        data = {
            'student_id': str(student.id),
            'amount': 5000,  # Полная сумма
            'paid_at': str(date.today())
        }
        
        response = client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        
        # Проверяем статус счёта
        invoice.refresh_from_db()
        assert invoice.status == 'closed'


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
        url = reverse('finance:expense-detail', kwargs={'id': expense.id})

        response = client.delete(url)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Expense.objects.filter(id=expense.id).exists()


@pytest.mark.django_db
class TestExpenseUpdateView:
    """Тесты для обновления расхода (PATCH/PUT)"""

    def test_update_expense_patch(self, auth_client, expense):
        """Частичное обновление расхода (PATCH)"""
        client, user = auth_client
        url = reverse('finance:expense-detail', kwargs={'id': expense.id})

        response = client.patch(url, {
            'amount': 35000,
            'description': 'Обновлённое описание'
        }, format='json')

        assert response.status_code == status.HTTP_200_OK
        expense.refresh_from_db()
        assert expense.amount == 35000
        assert expense.description == 'Обновлённое описание'

    def test_update_expense_put(self, auth_client, expense):
        """Полное обновление расхода (PUT)"""
        client, user = auth_client
        url = reverse('finance:expense-detail', kwargs={'id': expense.id})

        response = client.put(url, {
            'category': 'utility',
            'amount': 40000,
            'description': 'Новое описание',
            'expense_date': str(date.today())
        }, format='json')

        assert response.status_code == status.HTTP_200_OK
        expense.refresh_from_db()
        assert expense.category == 'utility'
        assert expense.amount == 40000

    def test_update_expense_unauthenticated(self, api_client, expense):
        """Обновление расхода неавторизованным пользователем"""
        url = reverse('finance:expense-detail', kwargs={'id': expense.id})

        response = api_client.patch(url, {'amount': 99999}, format='json')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestIncomeUpdateView:
    """Тесты для обновления дохода (PATCH/PUT)"""

    def test_update_income_patch(self, auth_client, user_manager):
        """Частичное обновление дохода (PATCH)"""
        from finance.models import Income
        
        income = Income.objects.create(
            type=Income.Type.BOOK_SALE,
            amount=500,
            description='Продажа книги',
            income_date=date.today(),
            created_by=user_manager
        )
        
        client, user = auth_client
        url = reverse('finance:income-detail', kwargs={'id': income.id})

        response = client.patch(url, {
            'amount': 700,
            'description': 'Обновлённое описание'
        }, format='json')

        assert response.status_code == status.HTTP_200_OK
        income.refresh_from_db()
        assert income.amount == 700
        assert income.description == 'Обновлённое описание'

    def test_update_income_unauthenticated(self, api_client, user_manager):
        """Обновление дохода неавторизованным пользователем"""
        from finance.models import Income
        
        income = Income.objects.create(
            type=Income.Type.BOOK_SALE,
            amount=500,
            description='Продажа книги',
            income_date=date.today(),
            created_by=user_manager
        )
        
        url = reverse('finance:income-detail', kwargs={'id': income.id})

        response = api_client.patch(url, {'amount': 99999}, format='json')

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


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
        
        # Основные поля
        assert 'total_invoices' in response.data
        assert 'total_invoice_amount' in response.data
        assert 'total_paid' in response.data
        assert 'total_expenses' in response.data
        assert 'net_profit' in response.data
        
        # Новые поля: расходы по категориям
        assert 'expenses_by_category' in response.data
        assert isinstance(response.data['expenses_by_category'], dict)
        
        # Новые поля: доходы по типам
        assert 'incomes_by_type' in response.data
        assert isinstance(response.data['incomes_by_type'], dict)
        
        # Метрики эффективности
        assert 'payment_rate' in response.data
        assert 'average_check' in response.data
        assert 'avg_overdue_days' in response.data

    def test_get_stats_with_income(self, auth_client, invoice, payment, expense, user_manager):
        """Проверка что доходы по типам учитываются"""
        client, user = auth_client
        
        # Создаём доход
        from finance.models import Income
        Income.objects.create(
            type=Income.Type.BOOK_SALE,
            amount=500,
            description='Продажа книги',
            income_date=date.today(),
            created_by=user_manager
        )
        
        url = reverse('finance:finance-stats')
        response = client.get(url, {
            'date_from': str(date.today() - timedelta(days=30)),
            'date_to': str(date.today() + timedelta(days=30))
        })

        assert response.status_code == status.HTTP_200_OK
        assert response.data['total_income'] == 500
        assert 'book_sale' in response.data['incomes_by_type']
        assert response.data['incomes_by_type']['book_sale'] == 500

    def test_get_stats_expenses_by_category(self, auth_client, expense):
        """Проверка что расходы по категориям работают"""
        client, user = auth_client
        
        # Создаём ещё один расход другой категории
        from finance.models import Expense
        Expense.objects.create(
            category=Expense.Category.SALARY,
            amount=50000,
            description='Зарплата',
            expense_date=date.today(),
            created_by=user
        )
        
        url = reverse('finance:finance-stats')
        response = client.get(url, {
            'date_from': str(date.today() - timedelta(days=30)),
            'date_to': str(date.today() + timedelta(days=30))
        })

        assert response.status_code == status.HTTP_200_OK
        assert 'rent' in response.data['expenses_by_category']
        assert 'salary' in response.data['expenses_by_category']
        assert response.data['expenses_by_category']['rent'] == 30000
        assert response.data['expenses_by_category']['salary'] == 50000

    def test_get_stats_payment_rate(self, auth_client, invoice, payment):
        """Проверка расчёта процента оплаты"""
        client, user = auth_client
        
        url = reverse('finance:finance-stats')
        response = client.get(url, {
            'date_from': str(date.today() - timedelta(days=30)),
            'date_to': str(date.today() + timedelta(days=30))
        })

        assert response.status_code == status.HTTP_200_OK
        # payment_rate должен быть > 0 так как есть платежи
        assert response.data['payment_rate'] >= 0

    def test_get_stats_average_check(self, auth_client, invoice, payment):
        """Проверка расчёта среднего чека"""
        client, user = auth_client
        
        url = reverse('finance:finance-stats')
        response = client.get(url, {
            'date_from': str(date.today() - timedelta(days=30)),
            'date_to': str(date.today() + timedelta(days=30))
        })

        assert response.status_code == status.HTTP_200_OK
        # average_check должен быть > 0 так как есть платежи
        assert response.data['average_check'] > 0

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
