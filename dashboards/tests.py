import pytest
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room
from groups.models import Group, Enrollment
from attendance.models import Attendance
from finance.models import Invoice, Payment, Expense, Income
from audit.models import ActionLog


User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def director_user():
    return User.objects.create_user(
        username='director',
        password='password123',
        role=User.Role.DIRECTOR,
        email='director@test.com',
        first_name='Директор',
        last_name='Тестов'
    )


@pytest.fixture
def manager_user():
    return User.objects.create_user(
        username='manager',
        password='password123',
        role=User.Role.MANAGER,
        email='manager@test.com',
        first_name='Менеджер',
        last_name='Тестов'
    )


@pytest.fixture
def mentor_user():
    mentor = Mentor.objects.create(
        full_name='Ментор Тестов',
        phone='+996555123456',
        specializations=['Python', 'Django']
    )
    user = User.objects.create_user(
        username='mentor',
        password='password123',
        role=User.Role.MENTOR,
        email='mentor@test.com',
        first_name='Ментор',
        last_name='Тестов',
        mentor_profile=mentor
    )
    return user


@pytest.fixture
def admin_user():
    return User.objects.create_user(
        username='admin',
        password='password123',
        role=User.Role.ADMIN,
        email='admin@test.com',
        first_name='Админ',
        last_name='Тестов'
    )


@pytest.fixture
def sample_data(director_user):
    """Создание тестовых данных"""
    # Курс
    course = Course.objects.create(
        name='Python Developer',
        category=Course.Category.IT,
        default_price=5000,
        duration_months=6
    )
    
    # Аудитория
    room = Room.objects.create(
        name='Room 101',
        capacity=15
    )
    
    # Ментор
    mentor = Mentor.objects.create(
        full_name='Ментор Тестов',
        phone='+996555123456',
        specializations=['Python']
    )
    
    # Группа
    group = Group.objects.create(
        name='Python-1',
        course=course,
        mentor=mentor,
        room=room,
        default_price=5000,
        max_students=12,
        started_at=date.today(),
        status=Group.Status.ACTIVE
    )
    
    # Студенты
    student1 = Student.objects.create(
        last_name='Иванов',
        first_name='Иван',
        phone='+996555111222',
        source=Student.Source.INSTAGRAM,
        created_by=director_user
    )
    
    student2 = Student.objects.create(
        last_name='Петров',
        first_name='Петр',
        phone='+996555333444',
        source=Student.Source.RECOMMENDATION,
        created_by=director_user
    )
    
    # Зачисления
    enrollment1 = Enrollment.objects.create(
        student=student1,
        group=group,
        custom_price=5000,
        status=Enrollment.Status.ACTIVE,
        enrolled_at=date.today(),
        created_by=director_user
    )
    
    enrollment2 = Enrollment.objects.create(
        student=student2,
        group=group,
        custom_price=4500,
        status=Enrollment.Status.ACTIVE,
        enrolled_at=date.today(),
        created_by=director_user
    )
    
    # Счета
    invoice1 = Invoice.objects.create(
        enrollment=enrollment1,
        student=student1,
        type=Invoice.Type.MONTHLY,
        amount=5000,
        period_start=date.today(),
        period_end=date.today() + timedelta(days=30),
        due_date=date.today() + timedelta(days=10),
        created_by=director_user
    )
    
    # Платежи
    payment1 = Payment.objects.create(
        invoice=invoice1,
        student=student1,
        amount=2500,
        paid_at=date.today(),
        accepted_by=director_user
    )
    
    # Расходы
    expense1 = Expense.objects.create(
        category=Expense.Category.SALARY,
        amount=3000,
        description='Зарплата ментора',
        expense_date=date.today(),
        created_by=director_user
    )
    
    # Доходы (книги)
    income1 = Income.objects.create(
        type=Income.Type.BOOK_SALE,
        amount=500,
        description='Продажа учебника',
        income_date=date.today(),
        student=student1,
        created_by=director_user
    )
    
    # Посещаемость
    Attendance.objects.create(
        enrollment=enrollment1,
        student=student1,
        group=group,
        lesson_date=date.today(),
        status=Attendance.Status.PRESENT,
        marked_by=mentor
    )
    
    return {
        'course': course,
        'room': room,
        'mentor': mentor,
        'group': group,
        'student1': student1,
        'student2': student2,
        'enrollment1': enrollment1,
        'enrollment2': enrollment2,
        'invoice1': invoice1,
        'payment1': payment1,
        'expense1': expense1,
        'income1': income1,
    }


@pytest.mark.django_db
class TestOwnerDashboards:
    """Тесты дашбордов владельца"""
    
    def test_owner_financial_stats_authenticated(self, api_client, director_user, sample_data):
        """Тест доступа к финансовой статистике"""
        api_client.force_authenticate(user=director_user)
        response = api_client.get('/api/statistics/owner/financial/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_revenue' in response.data
        assert 'net_profit' in response.data
        assert 'total_expenses' in response.data
    
    def test_owner_financial_stats_unauthenticated(self, api_client):
        """Тест доступа без авторизации"""
        response = api_client.get('/api/statistics/owner/financial/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_owner_business_metrics(self, api_client, director_user, sample_data):
        """Тест бизнес-метрик"""
        api_client.force_authenticate(user=director_user)
        response = api_client.get('/api/statistics/owner/business-metrics/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_students' in response.data
        assert 'active_students' in response.data
        assert 'active_groups' in response.data
    
    def test_owner_sales_stats(self, api_client, director_user, sample_data):
        """Тест статистики продаж"""
        api_client.force_authenticate(user=director_user)
        response = api_client.get('/api/statistics/owner/sales/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'new_students_by_source' in response.data
        assert 'trial_to_enrollment_conversion' in response.data
    
    def test_owner_risk_stats(self, api_client, director_user, sample_data):
        """Тест финансовых рисков"""
        api_client.force_authenticate(user=director_user)
        response = api_client.get('/api/statistics/owner/risks/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'top_debtors' in response.data
        assert 'overdue_by_days' in response.data
    
    def test_owner_mentor_effectiveness(self, api_client, director_user, sample_data):
        """Тест эффективности менторов"""
        api_client.force_authenticate(user=director_user)
        response = api_client.get('/api/statistics/owner/mentor-effectiveness/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'mentors_stats' in response.data


@pytest.mark.django_db
class TestManagerDashboards:
    """Тесты дашбордов менеджера"""
    
    def test_manager_student_stats(self, api_client, manager_user, sample_data):
        """Тест статистики студентов"""
        api_client.force_authenticate(user=manager_user)
        response = api_client.get('/api/statistics/manager/students/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'new_students_this_week' in response.data
        assert 'students_on_freeze' in response.data
    
    def test_manager_finance_stats(self, api_client, manager_user, sample_data):
        """Тест финансовой статистики"""
        api_client.force_authenticate(user=manager_user)
        response = api_client.get('/api/statistics/manager/finance/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'unpaid_invoices' in response.data
        assert 'payments_today' in response.data
    
    def test_manager_group_stats(self, api_client, manager_user, sample_data):
        """Тест статистики групп"""
        api_client.force_authenticate(user=manager_user)
        response = api_client.get('/api/statistics/manager/groups/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'groups_in_recruiting' in response.data
        assert 'low_fill_groups' in response.data
    
    def test_manager_attendance_stats(self, api_client, manager_user, sample_data):
        """Тест статистики посещаемости"""
        api_client.force_authenticate(user=manager_user)
        response = api_client.get('/api/statistics/manager/attendance/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'attendance_yesterday' in response.data
        assert 'trials_today' in response.data
    
    def test_manager_tasks(self, api_client, manager_user, sample_data):
        """Тест задач на день"""
        api_client.force_authenticate(user=manager_user)
        response = api_client.get('/api/statistics/manager/tasks/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'calls_to_make' in response.data


@pytest.mark.django_db
class TestMentorDashboards:
    """Тесты дашбордов ментора"""
    
    def test_mentor_groups_stats(self, api_client, mentor_user, sample_data):
        """Тест статистики групп ментора"""
        api_client.force_authenticate(user=mentor_user)
        response = api_client.get('/api/statistics/mentor/groups/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'my_groups' in response.data
        assert 'my_groups_count' in response.data
    
    def test_mentor_schedule_stats(self, api_client, mentor_user, sample_data):
        """Тест расписания"""
        api_client.force_authenticate(user=mentor_user)
        response = api_client.get('/api/statistics/mentor/schedule/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'schedule_today' in response.data
        assert 'schedule_this_week' in response.data
    
    def test_mentor_attendance_stats(self, api_client, mentor_user, sample_data):
        """Тест посещаемости"""
        api_client.force_authenticate(user=mentor_user)
        response = api_client.get('/api/statistics/mentor/attendance/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'group_attendance' in response.data
    
    def test_mentor_teaching_stats(self, api_client, mentor_user, sample_data):
        """Тест учебного процесса"""
        api_client.force_authenticate(user=mentor_user)
        response = api_client.get('/api/statistics/mentor/teaching/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'lessons_conducted' in response.data
    
    def test_mentor_individual_stats(self, api_client, mentor_user, sample_data):
        """Тест индивидуальных занятий"""
        api_client.force_authenticate(user=mentor_user)
        response = api_client.get('/api/statistics/mentor/individual/')
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_mentor_student_details(self, api_client, mentor_user, sample_data):
        """Тест деталей студентов"""
        api_client.force_authenticate(user=mentor_user)
        response = api_client.get('/api/statistics/mentor/student-details/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'student_contacts' in response.data


@pytest.mark.django_db
class TestAdminDashboards:
    """Тесты дашбордов администратора"""
    
    def test_admin_system_activity(self, api_client, admin_user):
        """Тест системной активности"""
        api_client.force_authenticate(user=admin_user)
        response = api_client.get('/api/statistics/admin/system-activity/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'logs_today' in response.data
        assert 'logs_this_week' in response.data
    
    def test_admin_user_activity(self, api_client, admin_user):
        """Тест активности пользователей"""
        api_client.force_authenticate(user=admin_user)
        response = api_client.get('/api/statistics/admin/user-activity/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'active_users' in response.data
        assert 'users_by_role' in response.data
    
    def test_admin_operations_control(self, api_client, admin_user):
        """Тест контроля операций"""
        api_client.force_authenticate(user=admin_user)
        response = api_client.get('/api/statistics/admin/operations-control/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'pending_payment_cancellations' in response.data
    
    def test_admin_users_stats(self, api_client, admin_user):
        """Тест статистики пользователей"""
        api_client.force_authenticate(user=admin_user)
        response = api_client.get('/api/statistics/admin/users/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'users_list' in response.data
    
    def test_admin_access_forbidden_for_manager(self, api_client, manager_user):
        """Тест запрета доступа менеджера к админ статистике"""
        api_client.force_authenticate(user=manager_user)
        response = api_client.get('/api/statistics/admin/system-activity/')
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestIncomeExpense:
    """Тесты доходов и расходов"""
    
    def test_expense_categories_extended(self):
        """Тест расширенных категорий расходов"""
        categories = [
            Expense.Category.SALARY,
            Expense.Category.RENT,
            Expense.Category.MARKETING,
            Expense.Category.BOOKS,
            Expense.Category.SOFTWARE,
        ]
        assert len(categories) == 5
    
    def test_income_types(self):
        """Тест типов доходов"""
        types = [
            Income.Type.BOOK_SALE,
            Income.Type.MATERIAL_SALE,
            Income.Type.INDIVIDUAL_CONSULTATION,
            Income.Type.DONATION,
        ]
        assert len(types) == 4
    
    def test_income_creation(self, director_user, sample_data):
        """Тест создания дохода"""
        income = Income.objects.create(
            type=Income.Type.BOOK_SALE,
            amount=300,
            description='Продажа книги',
            income_date=date.today(),
            created_by=director_user
        )
        
        assert income.type == Income.Type.BOOK_SALE
        assert income.amount == 300
    
    def test_expense_creation(self, director_user):
        """Тест создания расхода"""
        expense = Expense.objects.create(
            category=Expense.Category.BOOKS,
            amount=1000,
            description='Закупка учебников',
            expense_date=date.today(),
            created_by=director_user
        )
        
        assert expense.category == Expense.Category.BOOKS
        assert expense.amount == 1000
