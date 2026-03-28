from rest_framework import status, generics, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Count, Q, Avg, F
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone
from datetime import timedelta, date
from decimal import Decimal
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course
from groups.models import Group, Enrollment, Schedule
from attendance.models import Attendance
from finance.models import Invoice, Payment, Expense, Income
from audit.models import ActionLog

from dashboards.serializers import (
    # Owner
    OwnerFinancialStatsSerializer, OwnerBusinessMetricsSerializer,
    OwnerSalesStatsSerializer, OwnerRiskStatsSerializer,
    OwnerMentorEffectivenessSerializer,
    # Manager
    ManagerStudentStatsSerializer, ManagerFinanceStatsSerializer,
    ManagerGroupStatsSerializer, ManagerAttendanceStatsSerializer,
    ManagerTasksSerializer,
    # Mentor
    MentorGroupsStatsSerializer, MentorScheduleStatsSerializer,
    MentorAttendanceStatsSerializer, MentorTeachingStatsSerializer,
    MentorIndividualStatsSerializer, MentorStudentDetailsSerializer,
    # Admin
    AdminSystemActivitySerializer, AdminUserActivitySerializer,
    AdminOperationsControlSerializer, AdminUsersStatsSerializer,
    # Common
    DateRangeSerializer, ChartDataSerializer,
)


def get_date_range(request, default_days=30):
    """
    Получение диапазона дат из запроса.
    Поддерживает date_from/date_to или preset периоды.
    """
    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    period = request.query_params.get('period')
    
    today = timezone.now().date()
    
    if period:
        if period == 'today':
            date_from = today
            date_to = today
        elif period == 'week':
            date_from = today - timedelta(days=6)
            date_to = today
        elif period == 'month':
            date_from = today.replace(day=1)
            date_to = today
        elif period == 'quarter':
            date_from = today - timedelta(days=89)
            date_to = today
        elif period == 'year':
            date_from = today.replace(month=1, day=1)
            date_to = today
    else:
        if not date_from or not date_to:
            date_from = today - timedelta(days=default_days)
            date_to = today
        else:
            date_from = date.fromisoformat(date_from)
            date_to = date.fromisoformat(date_to)
    
    return date_from, date_to


def get_previous_date_range(date_from, date_to):
    """Получение предыдущего периода для сравнения"""
    days = (date_to - date_from).days + 1
    prev_to = date_from - timedelta(days=1)
    prev_from = prev_to - timedelta(days=days - 1)
    return prev_from, prev_to


# ==================== OWNER DASHBOARD ====================

@extend_schema(
    tags=['dashboards/owner'],
    summary='Финансовая статистика для владельца',
    description='Полная финансовая статистика: выручка, расходы, прибыль, задолженности, динамика',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('period', OpenApiTypes.STR, description='Период (today/week/month/quarter/year)'),
    ],
    responses={200: OwnerFinancialStatsSerializer}
)
class OwnerFinancialStatsView(APIView):
    """Финансовая статистика для владельца"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = get_date_range(request)
        prev_from, prev_to = get_previous_date_range(date_from, date_to)
        
        # Выручка: оплаченные счета + прочие доходы
        payments = Payment.objects.filter(
            paid_at__gte=date_from, paid_at__lte=date_to,
            cancellation_status=Payment.CancellationStatus.NONE
        )
        total_paid = payments.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        
        other_incomes = Income.objects.filter(
            income_date__gte=date_from, income_date__lte=date_to
        )
        total_other_income = other_incomes.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        
        total_revenue = total_paid + total_other_income
        
        # Сумма всех счетов
        invoices = Invoice.objects.filter(
            created_at__date__gte=date_from, created_at__date__lte=date_to,
            is_cancelled=False
        )
        total_invoice_amount = invoices.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        
        # Расходы
        expenses = Expense.objects.filter(
            expense_date__gte=date_from, expense_date__lte=date_to
        )
        total_expenses = expenses.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        
        # Расходы по категориям
        expenses_by_category = expenses.values('category').annotate(
            total=Sum('amount')
        )
        expenses_by_category_dict = {
            item['category']: Decimal(item['total']) 
            for item in expenses_by_category
        }
        
        # Чистая прибыль и рентабельность
        net_profit = total_revenue - total_expenses
        profit_margin = (net_profit / total_revenue * 100) if total_revenue > 0 else Decimal(0)
        
        # Дебиторская задолженность
        all_invoices = Invoice.objects.filter(is_cancelled=False)
        accounts_receivable = sum(inv.remaining for inv in all_invoices)

        # Просроченная задолженность (все просроченные счета на текущий момент)
        overdue_invoices = [
            inv for inv in all_invoices
            if inv.status == 'overdue'
        ]
        overdue_receivable = sum(inv.remaining for inv in overdue_invoices)
        
        # Динамика выручки
        prev_payments = Payment.objects.filter(
            paid_at__gte=prev_from, paid_at__lte=prev_to,
            cancellation_status=Payment.CancellationStatus.NONE
        )
        prev_total_paid = prev_payments.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        
        prev_other_incomes = Income.objects.filter(
            income_date__gte=prev_from, income_date__lte=prev_to
        )
        prev_total_other_income = prev_other_incomes.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        
        prev_revenue = prev_total_paid + prev_total_other_income
        revenue_growth = ((total_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue > 0 else Decimal(0)
        
        stats = {
            'total_revenue': total_revenue,
            'total_invoice_amount': total_invoice_amount,
            'total_paid': total_paid,
            'total_other_income': total_other_income,
            'total_expenses': total_expenses,
            'expenses_by_category': expenses_by_category_dict,
            'net_profit': net_profit,
            'profit_margin': round(profit_margin, 2),
            'accounts_receivable': accounts_receivable,
            'overdue_receivable': overdue_receivable,
            'overdue_invoices_count': len(overdue_invoices),
            'revenue_growth': round(revenue_growth, 2),
        }
        
        serializer = OwnerFinancialStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/owner'],
    summary='Бизнес-метрики для владельца',
    description='Метрики бизнеса: студенты, группы, курсы, средний чек',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('period', OpenApiTypes.STR, description='Период'),
    ],
    responses={200: OwnerBusinessMetricsSerializer}
)
class OwnerBusinessMetricsView(APIView):
    """Бизнес-метрики для владельца"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = get_date_range(request)
        
        # Студенты
        total_students = Student.objects.count()
        active_students = Student.objects.filter(
            enrollments__status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).distinct().count()
        
        new_students = Student.objects.filter(
            created_at__date__gte=date_from,
            created_at__date__lte=date_to
        ).count()
        
        # Отчисления за период
        churned_students = Enrollment.objects.filter(
            status=Enrollment.Status.EXPELLED,
            exited_at__gte=date_from,
            exited_at__lte=date_to
        ).count()
        
        # Коэффициенты
        active_enrollments = Enrollment.objects.filter(
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).count()
        student_churn_rate = Decimal(churned_students) / Decimal(active_enrollments + churned_students) * 100 if (active_enrollments + churned_students) > 0 else Decimal(0)
        student_retention_rate = Decimal(100) - student_churn_rate
        
        # Группы
        total_groups = Group.objects.count()
        active_groups = Group.objects.filter(status=Group.Status.ACTIVE).count()
        
        # Средний размер группы
        groups_with_students = Group.objects.annotate(
            student_count=Count('enrollments', filter=Q(enrollments__status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]))
        )
        avg_group_size = groups_with_students.aggregate(avg=Avg('student_count'))['avg'] or Decimal(0)
        
        # Заполняемость
        total_capacity = groups_with_students.aggregate(total=Sum('max_students'))['total'] or 0
        total_students_in_groups = groups_with_students.aggregate(total=Sum('student_count'))['total'] or 0
        group_capacity_utilization = Decimal(total_students_in_groups) / Decimal(total_capacity) * 100 if total_capacity > 0 else Decimal(0)
        
        # Средний чек на студента
        payments = Payment.objects.filter(
            paid_at__gte=date_from, paid_at__lte=date_to,
            cancellation_status=Payment.CancellationStatus.NONE
        )
        total_paid = payments.aggregate(total=Sum('amount'))['total'] or Decimal(0)
        avg_revenue_per_student = total_paid / Decimal(active_students) if active_students > 0 else Decimal(0)
        
        # Топ курсов
        courses_by_students = Course.objects.annotate(
            student_count=Count('group__enrollments', filter=Q(group__enrollments__status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]))
        ).order_by('-student_count')[:5]

        top_courses_by_students = [
            {'id': str(c.id), 'name': c.name, 'student_count': c.student_count}
            for c in courses_by_students
        ]

        # Выручка по курсам - сумма реальных платежей (не счетов)
        courses_by_revenue = Course.objects.annotate(
            revenue=Sum('group__enrollments__invoices__payments__amount', 
                       filter=Q(group__enrollments__invoices__payments__cancellation_status=Payment.CancellationStatus.NONE,
                               group__enrollments__invoices__payments__paid_at__gte=date_from,
                               group__enrollments__invoices__payments__paid_at__lte=date_to))
        ).order_by('-revenue')[:5]

        top_courses_by_revenue = [
            {'id': str(c.id), 'name': c.name, 'revenue': c.revenue or 0}
            for c in courses_by_revenue
        ]
        
        stats = {
            'total_students': total_students,
            'active_students': active_students,
            'new_students_this_period': new_students,
            'student_churn_rate': round(student_churn_rate, 2),
            'student_retention_rate': round(student_retention_rate, 2),
            'total_groups': total_groups,
            'active_groups': active_groups,
            'avg_group_size': round(avg_group_size, 1),
            'group_capacity_utilization': round(group_capacity_utilization, 2),
            'avg_revenue_per_student': round(avg_revenue_per_student, 2),
            'top_courses_by_students': top_courses_by_students,
            'top_courses_by_revenue': top_courses_by_revenue,
        }
        
        serializer = OwnerBusinessMetricsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/owner'],
    summary='Статистика продаж для владельца',
    description='Источники студентов, конверсия, воронка продаж',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('period', OpenApiTypes.STR, description='Период'),
    ],
    responses={200: OwnerSalesStatsSerializer}
)
class OwnerSalesStatsView(APIView):
    """Статистика продаж для владельца"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = get_date_range(request)

        # Источники
        new_students = Student.objects.filter(
            created_at__date__gte=date_from,
            created_at__date__lte=date_to
        )
        new_students_by_source = new_students.values('source').annotate(
            count=Count('id')
        )
        # Заменяем пустую строку на "Не указано"
        source_dict = {}
        for item in new_students_by_source:
            source = item['source'] if item['source'] else 'Не указано'
            source_dict[source] = source_dict.get(source, 0) + item['count']
        
        # Пробные занятия
        trials = Attendance.objects.filter(
            lesson_date__gte=date_from,
            lesson_date__lte=date_to,
            status=Attendance.Status.TRIAL
        )
        total_trials = trials.count()
        
        # Зачисления
        enrollments = Enrollment.objects.filter(
            enrolled_at__gte=date_from,
            enrolled_at__lte=date_to
        )
        total_enrollments = enrollments.count()
        
        # Конверсия
        conversion_rate = Decimal(total_enrollments) / Decimal(total_trials) * 100 if total_trials > 0 else Decimal(0)
        
        # Воронка (заявки -> пробные -> зачисления)
        # Примечание: если будет модель заявок, добавить сюда
        enrollment_funnel = {
            'trials': total_trials,
            'enrollments': total_enrollments,
        }
        
        stats = {
            'new_students_by_source': source_dict,
            'trial_to_enrollment_conversion': round(conversion_rate, 2),
            'total_trials_this_period': total_trials,
            'total_enrollments_this_period': total_enrollments,
            'enrollment_funnel': enrollment_funnel,
        }
        
        serializer = OwnerSalesStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/owner'],
    summary='Финансовые риски для владельца',
    description='Должники, просрочки, прогноз выручки',
    responses={200: OwnerRiskStatsSerializer}
)
class OwnerRiskStatsView(APIView):
    """Финансовые риски для владельца"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Получаем параметры периода для план/факт
        date_from, date_to = get_date_range(request, default_days=0)
        
        # Если не указаны date_from/date_to и period, используем текущий месяц
        if not request.query_params.get('date_from') and not request.query_params.get('date_to') and not request.query_params.get('period'):
            date_from = date.today().replace(day=1)
            date_to = date.today()

        # Топ должников
        students_with_debt = []
        for student in Student.objects.all()[:100]:
            stats = student.get_financial_stats()
            if stats['balance'] > 0:
                students_with_debt.append({
                    'id': str(student.id),
                    'name': f"{student.last_name} {student.first_name}",
                    'balance': stats['balance'],
                    'overdue_days': stats['overdue_days'],
                })

        students_with_debt.sort(key=lambda x: x['balance'], reverse=True)
        top_debtors = students_with_debt[:10]

        # Подробные должники
        detailed_debtors = self._get_detailed_debtors()

        # Просрочка по группам
        all_invoices = Invoice.objects.filter(is_cancelled=False)
        overdue_7 = sum(inv.remaining for inv in all_invoices if inv.status == 'overdue' and (date.today() - inv.due_date).days > 7)
        overdue_14 = sum(inv.remaining for inv in all_invoices if inv.status == 'overdue' and (date.today() - inv.due_date).days > 14)
        overdue_30 = sum(inv.remaining for inv in all_invoices if inv.status == 'overdue' and (date.today() - inv.due_date).days > 30)

        overdue_by_days = {
            '>7': overdue_7,
            '>14': overdue_14,
            '>30': overdue_30,
        }

        # Прогноз выручки на следующий месяц
        enrollments = Enrollment.objects.filter(
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).select_related('group', 'group__course')

        next_month_revenue = sum(
            enrollment.effective_price
            for enrollment in enrollments
            if enrollment.effective_price
        ) or 0

        # План/факт по месяцам
        plan_fact = self._get_plan_fact(date_from, date_to)

        # Расходы
        expenses_stats = self._get_expenses_stats()

        stats = {
            'top_debtors': top_debtors,
            'detailed_debtors': detailed_debtors,
            'overdue_by_days': overdue_by_days,
            'next_month_revenue_forecast': next_month_revenue,
            'plan_fact': plan_fact,
            'expenses_by_category': expenses_stats['by_category'],
            'expenses_total': expenses_stats['total'],
            'expenses_previous_month': expenses_stats['previous_month'],
            'expenses_growth': expenses_stats['growth'],
        }

        serializer = OwnerRiskStatsSerializer(stats)
        return Response(serializer.data)

    def _get_detailed_debtors(self):
        """Получение подробной информации о должниках"""
        detailed = []
        today = date.today()

        for student in Student.objects.all():
            stats = student.get_financial_stats()
            
            # Пропускаем если нет задолженности
            if stats['balance'] <= 0 and stats['overdue_amount'] <= 0:
                continue

            # Получаем неоплаченные счета
            unpaid_invoices = [
                inv for inv in student.invoices.filter(is_cancelled=False)
                if inv.status in ['pending', 'partial', 'overdue'] and inv.remaining > 0
            ]

            # Получаем последний платеж
            last_payment = student.payments.filter(
                cancellation_status=Payment.CancellationStatus.NONE
            ).order_by('-paid_at').first()

            detailed.append({
                'id': str(student.id),
                'name': f"{student.last_name} {student.first_name}",
                'phone': student.phone,
                'balance': stats['balance'],
                'overdue_amount': stats['overdue_amount'],
                'overdue_days': stats['overdue_days'],
                'overdue_since': stats.get('overdue_since'),
                'invoices_count': len(unpaid_invoices),
                'last_payment_date': last_payment.paid_at if last_payment else None,
                'last_payment_amount': last_payment.amount if last_payment else None,
            })

        # Сортируем по overdue_amount
        detailed.sort(key=lambda x: x['overdue_amount'], reverse=True)
        return detailed

    def _get_plan_fact(self, date_from=None, date_to=None):
        """План/факт анализ по месяцам"""
        if date_from is None:
            date_from = date.today().replace(day=1)
        if date_to is None:
            date_to = date.today()
        
        result = []
        current = date_from.replace(day=1)
        
        while current <= date_to:
            # Конец месяца
            if current.month == 12:
                month_end = current.replace(year=current.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = current.replace(month=current.month + 1, day=1) - timedelta(days=1)
            
            # Фактический конец месяца — минимальная из month_end и date_to
            actual_end = min(month_end, date_to)
            
            month_label = current.strftime('%Y-%m')
            
            # План: сумма effective_price всех активных зачислений на начало месяца
            # Берём зачисления, которые были активны на начало месяца
            active_enrollments = Enrollment.objects.filter(
                status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN],
                enrolled_at__lte=current
            ).select_related('group', 'group__course')
            
            # Исключаем зачисления, которые уже завершились до этого месяца
            active_enrollments = [
                e for e in active_enrollments
                if not (e.exited_at and e.exited_at < current)
            ]
            
            plan = sum(
                enrollment.effective_price
                for enrollment in active_enrollments
                if enrollment.effective_price
            ) or 0
            
            # Факт: сумма оплат за этот месяц
            payments = Payment.objects.filter(
                paid_at__gte=current,
                paid_at__lte=actual_end,
                cancellation_status=Payment.CancellationStatus.NONE
            )
            fact = payments.aggregate(total=Sum('amount'))['total'] or 0
            
            # Отклонение
            variance = fact - plan
            variance_percent = (fact / plan * 100) if plan > 0 else 0
            
            result.append({
                'month': month_label,
                'plan': plan,
                'fact': fact,
                'variance': variance,
                'variance_percent': round(variance_percent, 2),
            })
            
            # Переход к следующему месяцу
            if current.month == 12:
                current = current.replace(year=current.year + 1, month=1, day=1)
            else:
                current = current.replace(month=current.month + 1, day=1)
        
        return result

    def _get_expenses_stats(self):
        """Статистика по расходам"""
        today = date.today()
        current_month_start = today.replace(day=1)
        
        # Предыдущий месяц
        if current_month_start.month == 1:
            prev_month_start = current_month_start.replace(year=current_month_start.year - 1, month=12, day=1)
        else:
            prev_month_start = current_month_start.replace(month=current_month_start.month - 1, day=1)
        prev_month_end = current_month_start - timedelta(days=1)

        # Расходы за текущий месяц по категориям
        expenses_current = Expense.objects.filter(expense_date__gte=current_month_start)
        
        by_category = {}
        total_current = 0
        
        for category in Expense.Category:
            amount = expenses_current.filter(category=category.value).aggregate(
                total=Sum('amount')
            )['total'] or 0
            by_category[category.value] = amount
            total_current += amount

        # Расходы за предыдущий месяц
        expenses_previous = Expense.objects.filter(
            expense_date__gte=prev_month_start,
            expense_date__lte=prev_month_end
        )
        total_previous = expenses_previous.aggregate(total=Sum('amount'))['total'] or 0

        # Рост расходов
        growth = ((total_current - total_previous) / total_previous * 100) if total_previous > 0 else 0

        return {
            'by_category': by_category,
            'total': total_current,
            'previous_month': total_previous,
            'growth': round(growth, 2),
        }


@extend_schema(
    tags=['dashboards/owner'],
    summary='Эффективность менторов для владельца',
    description='Статистика по менторам: студенты, группы, посещаемость',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('period', OpenApiTypes.STR, description='Период (today/week/month/quarter/year)'),
    ],
    responses={200: OwnerMentorEffectivenessSerializer}
)
class OwnerMentorEffectivenessView(APIView):
    """Эффективность менторов для владельца"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Получаем параметры периода
        date_from, date_to = get_date_range(request, default_days=30)
        
        mentors_stats = []
        total_students = 0
        total_attendance = 0
        count = 0

        for mentor in Mentor.objects.all():
            groups = mentor.group_set.filter(status=Group.Status.ACTIVE)
            active_groups = groups.count()

            students = Enrollment.objects.filter(
                group__in=groups,
                status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
            ).count()

            # Посещаемость за выбранный период
            attendances = Attendance.objects.filter(
                group__in=groups,
                lesson_date__gte=date_from,
                lesson_date__lte=date_to
            )
            if attendances.count() > 0:
                attendance_rate = (
                    attendances.filter(status__in=['present', 'late']).count() /
                    attendances.count() * 100
                )
            else:
                attendance_rate = 0

            mentors_stats.append({
                'id': str(mentor.id),
                'full_name': mentor.full_name,
                'groups_count': active_groups,
                'students_count': students,
                'attendance_rate': round(attendance_rate, 2),
            })

            total_students += students
            total_attendance += attendance_rate
            count += 1

        avg_students = Decimal(total_students) / Decimal(count) if count > 0 else Decimal(0)
        avg_attendance = Decimal(total_attendance) / Decimal(count) if count > 0 else Decimal(0)

        stats = {
            'mentors_stats': mentors_stats,
            'avg_students_per_mentor': round(avg_students, 1),
            'avg_attendance_per_mentor': round(avg_attendance, 2),
        }

        serializer = OwnerMentorEffectivenessSerializer(stats)
        return Response(serializer.data)


# ==================== MANAGER DASHBOARD ====================

@extend_schema(
    tags=['dashboards/manager'],
    summary='Статистика студентов для менеджера',
    description='Новые студенты, заморозки, завершающие обучение, без договора',
    responses={200: ManagerStudentStatsSerializer}
)
class ManagerStudentStatsView(APIView):
    """Статистика студентов для менеджера"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        week_ago = today - timedelta(days=7)
        
        # Новые студенты за неделю
        new_students = Student.objects.filter(
            created_at__date__gte=week_ago
        ).count()
        
        # На заморозке
        students_on_freeze = Enrollment.objects.filter(
            status=Enrollment.Status.FROZEN,
            freeze_until__isnull=False
        ).count()
        
        # Завершающие обучение (группы заканчиваются в ближайшее время)
        students_exiting = Enrollment.objects.filter(
            status=Enrollment.Status.ACTIVE,
            group__ended_at__isnull=False,
            group__ended_at__lte=today + timedelta(days=14)
        ).count()
        
        # Без договора
        students_without_contract = Enrollment.objects.filter(
            contract_status__in=['none', 'pending']
        ).count()
        
        # Студенты для обзвона (с просрочкой)
        students_to_contact = []
        for student in Student.objects.all()[:50]:
            stats = student.get_financial_stats()
            if stats['is_overdue']:
                students_to_contact.append({
                    'id': str(student.id),
                    'name': f"{student.last_name} {student.first_name}",
                    'phone': student.phone,
                    'overdue_amount': stats['overdue_amount'],
                    'overdue_days': stats['overdue_days'],
                })
        
        stats = {
            'new_students_this_week': new_students,
            'students_on_freeze': students_on_freeze,
            'students_exiting_soon': students_exiting,
            'students_without_contract': students_without_contract,
            'students_to_contact': students_to_contact[:20],
        }
        
        serializer = ManagerStudentStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/manager'],
    summary='Операционная финансовая статистика для менеджера',
    description='Неоплаченные счета, просрочки, поступления, счета к выставлению',
    responses={200: ManagerFinanceStatsSerializer}
)
class ManagerFinanceStatsView(APIView):
    """Операционная финансовая статистика для менеджера"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        week_ago = today - timedelta(days=6)
        
        # Неоплаченные счета
        unpaid_invoices = []
        for inv in Invoice.objects.filter(is_cancelled=False)[:50]:
            if inv.remaining > 0:
                unpaid_invoices.append({
                    'id': str(inv.id),
                    'student': str(inv.student),
                    'amount': inv.amount,
                    'remaining': inv.remaining,
                    'due_date': str(inv.due_date),
                    'status': inv.status,
                })
        
        # Просроченные для обзвона
        overdue_invoices = [
            inv for inv in unpaid_invoices 
            if inv['status'] == 'overdue'
        ][:20]
        
        # Поступления за сегодня
        payments_today = Payment.objects.filter(
            paid_at=today,
            cancellation_status=Payment.CancellationStatus.NONE
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Поступления за неделю
        payments_week = Payment.objects.filter(
            paid_at__gte=week_ago,
            cancellation_status=Payment.CancellationStatus.NONE
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Счета к выставлению (зачисления без счетов за этот месяц)
        invoices_to_create = []
        for enrollment in Enrollment.objects.filter(status__in=['active', 'frozen'])[:30]:
            has_invoice = enrollment.invoices.filter(
                period_start__month=today.month,
                is_cancelled=False
            ).exists()
            if not has_invoice:
                invoices_to_create.append({
                    'enrollment_id': str(enrollment.id),
                    'student': str(enrollment.student),
                    'group': str(enrollment.group),
                    'effective_price': enrollment.effective_price,
                })
        
        stats = {
            'unpaid_invoices': unpaid_invoices[:20],
            'overdue_invoices': overdue_invoices,
            'payments_today': payments_today,
            'payments_this_week': payments_week,
            'invoices_to_create': invoices_to_create[:10],
        }
        
        serializer = ManagerFinanceStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/manager'],
    summary='Статистика групп для менеджера',
    description='Группы в наборе, начинающиеся, с низкой заполняемостью, завершающиеся',
    responses={200: ManagerGroupStatsSerializer}
)
class ManagerGroupStatsView(APIView):
    """Статистика групп для менеджера"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        
        # Группы в наборе
        groups_in_recruiting = Group.objects.filter(
            status=Group.Status.RECRUITING
        ).annotate(
            student_count=Count('enrollments', filter=Q(enrollments__status__in=['active', 'frozen']))
        )
        groups_in_recruiting_data = [
            {
                'id': str(g.id),
                'name': g.name,
                'course': g.course.name,
                'students': g.student_count,
                'max_students': g.max_students,
            }
            for g in groups_in_recruiting
        ]
        
        # Начинающиеся скоро
        groups_starting = Group.objects.filter(
            started_at__gte=today,
            started_at__lte=today + timedelta(days=14),
            status__in=['recruiting', 'active']
        )
        groups_starting_data = [
            {
                'id': str(g.id),
                'name': g.name,
                'started_at': str(g.started_at),
            }
            for g in groups_starting
        ]
        
        # С низкой заполняемостью
        low_fill_groups = Group.objects.filter(
            status=Group.Status.ACTIVE
        ).annotate(
            student_count=Count('enrollments', filter=Q(enrollments__status__in=['active', 'frozen']))
        ).filter(
            student_count__lt=F('max_students') * 0.5
        )
        low_fill_data = [
            {
                'id': str(g.id),
                'name': g.name,
                'students': g.student_count,
                'max_students': g.max_students,
                'fill_percent': round(g.student_count / g.max_students * 100, 1) if g.max_students > 0 else 0,
            }
            for g in low_fill_groups
        ]
        
        # Завершающиеся в этом месяце
        groups_finishing = Group.objects.filter(
            ended_at__isnull=False,
            ended_at__month=today.month,
            status=Group.Status.ACTIVE
        )
        groups_finishing_data = [
            {
                'id': str(g.id),
                'name': g.name,
                'ended_at': str(g.ended_at),
            }
            for g in groups_finishing
        ]
        
        stats = {
            'groups_in_recruiting': groups_in_recruiting_data,
            'groups_starting_soon': groups_starting_data,
            'low_fill_groups': low_fill_data,
            'groups_finishing_this_month': groups_finishing_data,
        }
        
        serializer = ManagerGroupStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/manager'],
    summary='Статистика посещаемости для менеджера',
    description='Посещаемость за вчера/сегодня, студенты с низкой посещаемостью, пробные',
    responses={200: ManagerAttendanceStatsSerializer}
)
class ManagerAttendanceStatsView(APIView):
    """Статистика посещаемости для менеджера"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        yesterday = today - timedelta(days=1)
        week_ago = today - timedelta(days=7)
        
        # Посещаемость за вчера по группам
        attendance_yesterday = Attendance.objects.filter(
            lesson_date=yesterday
        ).values('group__name').annotate(
            present=Count('id', filter=Q(status='present')),
            absent=Count('id', filter=Q(status='absent')),
            late=Count('id', filter=Q(status='late')),
        )
        attendance_yesterday_dict = {
            item['group__name']: {
                'present': item['present'],
                'absent': item['absent'],
                'late': item['late'],
            }
            for item in attendance_yesterday
        }
        
        # Посещаемость за сегодня
        attendance_today = Attendance.objects.filter(
            lesson_date=today
        ).values('group__name').annotate(
            present=Count('id', filter=Q(status='present')),
            absent=Count('id', filter=Q(status='absent')),
            late=Count('id', filter=Q(status='late')),
        )
        attendance_today_dict = {
            item['group__name']: {
                'present': item['present'],
                'absent': item['absent'],
                'late': item['late'],
            }
            for item in attendance_today
        }
        
        # Студенты с низкой посещаемостью (<50% за месяц)
        low_attendance_students = []
        for enrollment in Enrollment.objects.filter(status='active')[:100]:
            attendances = Attendance.objects.filter(
                enrollment=enrollment,
                lesson_date__gte=week_ago
            )
            if attendances.count() >= 2:
                rate = attendances.filter(status__in=['present', 'late']).count() / attendances.count() * 100
                if rate < 50:
                    low_attendance_students.append({
                        'id': str(enrollment.student.id),
                        'name': str(enrollment.student),
                        'group': str(enrollment.group),
                        'attendance_rate': round(rate, 1),
                    })
        
        # Пробные на сегодня
        trials_today = Attendance.objects.filter(
            lesson_date=today,
            status='trial'
        ).select_related('student', 'group')
        trials_today_data = [
            {
                'id': str(t.id),
                'student': str(t.student),
                'group': str(t.group),
                'phone': t.student.phone,
            }
            for t in trials_today
        ]
        
        # Пробные на неделю
        trials_week = Attendance.objects.filter(
            lesson_date__gte=today,
            lesson_date__lte=today + timedelta(days=7),
            status='trial'
        ).select_related('student', 'group')
        trials_week_data = [
            {
                'id': str(t.id),
                'student': str(t.student),
                'group': str(t.group),
                'lesson_date': str(t.lesson_date),
            }
            for t in trials_week
        ]
        
        stats = {
            'attendance_yesterday': attendance_yesterday_dict,
            'attendance_today': attendance_today_dict,
            'low_attendance_students': low_attendance_students[:10],
            'trials_today': trials_today_data,
            'trials_this_week': trials_week_data,
        }
        
        serializer = ManagerAttendanceStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/manager'],
    summary='Задачи на день для менеджера',
    description='Список студентов для обзвона, встречи, необработанные заявки',
    responses={200: ManagerTasksSerializer}
)
class ManagerTasksView(APIView):
    """Задачи на день для менеджера"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        
        # Студенты для обзвона (с просрочкой)
        calls_to_make = []
        for student in Student.objects.all()[:30]:
            stats = student.get_financial_stats()
            if stats['is_overdue'] and stats['overdue_days'] > 3:
                calls_to_make.append({
                    'id': str(student.id),
                    'name': str(student),
                    'phone': student.phone,
                    'overdue_amount': stats['overdue_amount'],
                    'overdue_days': stats['overdue_days'],
                    'priority': 'high' if stats['overdue_days'] > 14 else 'medium',
                })
        
        # Встречи на сегодня (пробные занятия)
        meetings = Attendance.objects.filter(
            lesson_date=today,
            status='trial'
        ).select_related('student')
        meetings_today = [
            {
                'time': '14:00',  # Нужно добавить время в модель
                'student': str(m.student),
                'group': str(m.group),
                'type': 'Пробное занятие',
            }
            for m in meetings
        ]
        
        # Необработанные заявки (если будет модель)
        pending_applications = 0
        
        stats = {
            'calls_to_make': calls_to_make[:15],
            'meetings_today': meetings_today,
            'pending_applications': pending_applications,
        }
        
        serializer = ManagerTasksSerializer(stats)
        return Response(serializer.data)


# ==================== MENTOR DASHBOARD ====================

@extend_schema(
    tags=['dashboards/mentor'],
    summary='Мои группы для ментора',
    description='Список активных групп ментора, количество, студенты',
    responses={200: MentorGroupsStatsSerializer}
)
class MentorGroupsStatsView(APIView):
    """Статистика групп для ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mentor = request.user.mentor_profile
        
        if not mentor:
            return Response(
                {'detail': 'У пользователя нет профиля ментора'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        my_groups = Group.objects.filter(
            mentor=mentor,
            status=Group.Status.ACTIVE
        ).annotate(
            student_count=Count('enrollments', filter=Q(enrollments__status__in=['active', 'frozen']))
        )
        
        my_groups_data = [
            {
                'id': str(g.id),
                'name': g.name,
                'course': g.course.name,
                'students': g.student_count,
                'schedule': g.schedule,
            }
            for g in my_groups
        ]
        
        total_students = sum(g['students'] for g in my_groups_data)
        
        stats = {
            'my_groups': my_groups_data,
            'my_groups_count': my_groups.count(),
            'total_students': total_students,
        }
        
        serializer = MentorGroupsStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/mentor'],
    summary='Расписание для ментора',
    description='Занятия на сегодня, на неделю, на следующую неделю',
    responses={200: MentorScheduleStatsSerializer}
)
class MentorScheduleStatsView(APIView):
    """Расписание для ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mentor = request.user.mentor_profile
        
        if not mentor:
            return Response(
                {'detail': 'У пользователя нет профиля ментора'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        today = date.today()
        
        # Группы ментора
        my_groups = Group.objects.filter(mentor=mentor, status=Group.Status.ACTIVE)
        
        # Расписание на сегодня
        schedule_today = []
        for group in my_groups:
            schedules = group.schedules.filter(is_active=True)
            for s in schedules:
                if s.day_of_week == today.strftime('%A').lower():
                    schedule_today.append({
                        'group': group.name,
                        'room': s.room.name if s.room else group.room.name,
                        'start_time': str(s.start_time),
                        'end_time': str(s.end_time),
                    })
        
        # Расписание на неделю
        schedule_week = []
        days_map = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        for i in range(7):
            d = today + timedelta(days=i)
            day_name = days_map[d.weekday()]
            for group in my_groups:
                schedules = group.schedules.filter(is_active=True, day_of_week=day_name)
                for s in schedules:
                    schedule_week.append({
                        'date': str(d),
                        'day': d.strftime('%A'),
                        'group': group.name,
                        'start_time': str(s.start_time),
                        'end_time': str(s.end_time),
                    })
        
        # Расписание на следующую неделю
        schedule_next_week = []
        for i in range(7, 14):
            d = today + timedelta(days=i)
            day_name = days_map[d.weekday()]
            for group in my_groups:
                schedules = group.schedules.filter(is_active=True, day_of_week=day_name)
                for s in schedules:
                    schedule_next_week.append({
                        'date': str(d),
                        'day': d.strftime('%A'),
                        'group': group.name,
                        'start_time': str(s.start_time),
                        'end_time': str(s.end_time),
                    })
        
        stats = {
            'schedule_today': schedule_today,
            'schedule_this_week': schedule_week,
            'schedule_next_week': schedule_next_week,
        }
        
        serializer = MentorScheduleStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/mentor'],
    summary='Посещаемость для ментора',
    description='Посещаемость по группам, отсутствующие, опаздывающие',
    responses={200: MentorAttendanceStatsSerializer}
)
class MentorAttendanceStatsView(APIView):
    """Посещаемость для ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mentor = request.user.mentor_profile
        
        if not mentor:
            return Response(
                {'detail': 'У пользователя нет профиля ментора'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        my_groups = Group.objects.filter(mentor=mentor, status=Group.Status.ACTIVE)
        month_ago = date.today() - timedelta(days=30)
        
        # Посещаемость по группам
        group_attendance = []
        for group in my_groups:
            attendances = Attendance.objects.filter(
                group=group,
                lesson_date__gte=month_ago
            )
            if attendances.count() > 0:
                rate = attendances.filter(status__in=['present', 'late']).count() / attendances.count() * 100
            else:
                rate = 0
            
            group_attendance.append({
                'group': group.name,
                'total_lessons': attendances.count(),
                'attendance_rate': round(rate, 1),
            })
        
        # Часто отсутствующие
        absent_students = []
        for enrollment in Enrollment.objects.filter(group__in=my_groups, status='active'):
            attendances = Attendance.objects.filter(
                enrollment=enrollment,
                lesson_date__gte=month_ago
            )
            if attendances.count() >= 4:
                absent_rate = attendances.filter(status='absent').count() / attendances.count() * 100
                if absent_rate > 30:
                    absent_students.append({
                        'name': str(enrollment.student),
                        'group': str(enrollment.group),
                        'absent_rate': round(absent_rate, 1),
                    })
        
        # Часто опаздывающие
        late_students = []
        for enrollment in Enrollment.objects.filter(group__in=my_groups, status='active'):
            attendances = Attendance.objects.filter(
                enrollment=enrollment,
                lesson_date__gte=month_ago
            )
            if attendances.count() >= 4:
                late_rate = attendances.filter(status='late').count() / attendances.count() * 100
                if late_rate > 20:
                    late_students.append({
                        'name': str(enrollment.student),
                        'group': str(enrollment.group),
                        'late_rate': round(late_rate, 1),
                    })
        
        stats = {
            'group_attendance': group_attendance,
            'absent_students': absent_students[:10],
            'late_students': late_students[:10],
        }
        
        serializer = MentorAttendanceStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/mentor'],
    summary='Учебный процесс для ментора',
    description='Проведённые занятия, часы, завершающие, отстающие',
    responses={200: MentorTeachingStatsSerializer}
)
class MentorTeachingStatsView(APIView):
    """Учебный процесс для ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mentor = request.user.mentor_profile
        
        if not mentor:
            return Response(
                {'detail': 'У пользователя нет профиля ментора'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        my_groups = Group.objects.filter(mentor=mentor, status=Group.Status.ACTIVE)
        
        # Проведённые занятия
        lessons = Attendance.objects.filter(
            group__in=my_groups,
            marked_by=request.user
        ).count()
        
        # Часы (примерно по 1.5 часа за занятие)
        teaching_hours = lessons
        
        # Завершающие скоро
        students_finishing = []
        for enrollment in Enrollment.objects.filter(group__in=my_groups, status='active'):
            if enrollment.group.ended_at:
                days_left = (enrollment.group.ended_at - date.today()).days
                if 0 < days_left <= 30:
                    students_finishing.append({
                        'name': str(enrollment.student),
                        'group': str(enrollment.group),
                        'days_left': days_left,
                    })
        
        # Отстающие по посещаемости
        students_falling_behind = []
        month_ago = date.today() - timedelta(days=30)
        for enrollment in Enrollment.objects.filter(group__in=my_groups, status='active'):
            attendances = Attendance.objects.filter(
                enrollment=enrollment,
                lesson_date__gte=month_ago
            )
            if attendances.count() >= 4:
                rate = attendances.filter(status__in=['present', 'late']).count() / attendances.count() * 100
                if rate < 60:
                    students_falling_behind.append({
                        'name': str(enrollment.student),
                        'group': str(enrollment.group),
                        'attendance_rate': round(rate, 1),
                    })
        
        stats = {
            'lessons_conducted': lessons,
            'teaching_hours': teaching_hours,
            'students_finishing_soon': students_finishing[:10],
            'students_falling_behind': students_falling_behind[:10],
        }
        
        serializer = MentorTeachingStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/mentor'],
    summary='Индивидуальные занятия для ментора',
    description='Индивидуальные студенты, счета, расписание',
    responses={200: MentorIndividualStatsSerializer}
)
class MentorIndividualStatsView(APIView):
    """Индивидуальные занятия для ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mentor = request.user.mentor_profile
        
        if not mentor:
            return Response(
                {'detail': 'У пользователя нет профиля ментора'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Индивидуальные группы
        individual_groups = Group.objects.filter(
            mentor=mentor,
            group_type=Group.GroupType.INDIVIDUAL,
            status=Group.Status.ACTIVE
        )
        
        individual_students = []
        for group in individual_groups:
            enrollment = Enrollment.objects.filter(
                group=group,
                status='active'
            ).first()
            if enrollment:
                individual_students.append({
                    'id': str(enrollment.student.id),
                    'name': str(enrollment.student),
                    'group': group.name,
                    'price': enrollment.effective_price,
                })
        
        # Счета по индивидуальным
        individual_invoices = []
        for inv in Invoice.objects.filter(mentor=mentor, is_cancelled=False)[:10]:
            individual_invoices.append({
                'id': str(inv.id),
                'student': str(inv.student),
                'amount': inv.amount,
                'remaining': inv.remaining,
                'due_date': str(inv.due_date),
                'status': inv.status,
            })
        
        stats = {
            'individual_students': individual_students,
            'individual_invoices': individual_invoices,
        }
        
        serializer = MentorIndividualStatsSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/mentor'],
    summary='Детали студентов для ментора',
    description='Контакты, статусы, финансовые статусы, заметки',
    responses={200: MentorStudentDetailsSerializer}
)
class MentorStudentDetailsView(APIView):
    """Детали студентов для ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mentor = request.user.mentor_profile
        
        if not mentor:
            return Response(
                {'detail': 'У пользователя нет профиля ментора'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        my_groups = Group.objects.filter(mentor=mentor, status=Group.Status.ACTIVE)
        
        student_contacts = []
        enrollment_statuses = []
        financial_statuses = []
        
        for enrollment in Enrollment.objects.filter(group__in=my_groups, status__in=['active', 'frozen']):
            student = enrollment.student
            
            student_contacts.append({
                'id': str(student.id),
                'name': str(student),
                'phone': student.phone,
                'parent_phone': student.parent_phone,
            })
            
            enrollment_statuses.append({
                'student': str(student),
                'group': str(enrollment.group),
                'status': enrollment.get_status_display(),
                'contract_status': enrollment.get_contract_status_display(),
            })
            
            fin_stats = student.get_financial_stats()
            financial_statuses.append({
                'student': str(student),
                'balance': fin_stats['balance'],
                'is_overdue': fin_stats['is_overdue'],
                'overdue_amount': fin_stats['overdue_amount'],
            })
        
        stats = {
            'student_contacts': student_contacts,
            'enrollment_statuses': enrollment_statuses,
            'financial_statuses': financial_statuses,
            'student_notes': [],  # Заметки пока не реализованы
        }

        serializer = MentorStudentDetailsSerializer(stats)
        return Response(serializer.data)


# ==================== ADMIN DASHBOARD ====================

@extend_schema(
    tags=['dashboards/admin'],
    summary='Системная активность для администратора',
    description='Логи действий, удалённые записи',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
    ],
    responses={200: AdminSystemActivitySerializer}
)
class AdminSystemActivityView(APIView):
    """Системная активность для администратора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        week_ago = today - timedelta(days=6)
        
        # Проверка роли
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только директор или администратор'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Логи за сегодня
        logs_today = ActionLog.objects.filter(
            created_at__date=today
        ).count()
        
        # Логи за неделю
        logs_this_week = ActionLog.objects.filter(
            created_at__date__gte=week_ago
        ).count()
        
        # Логи по типам
        logs_by_action = ActionLog.objects.values('action').annotate(
            count=Count('id')
        )
        logs_by_action_dict = {
            item['action']: item['count']
            for item in logs_by_action
        }
        
        # Удалённые записи (ActionLog нельзя удалить, но можно показать последние)
        deleted_records = []
        
        stats = {
            'logs_today': logs_today,
            'logs_this_week': logs_this_week,
            'logs_by_action': logs_by_action_dict,
            'deleted_records': deleted_records,
        }
        
        serializer = AdminSystemActivitySerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/admin'],
    summary='Активность пользователей для администратора',
    description='Активные пользователи, по ролям, новые, последние входы',
    responses={200: AdminUserActivitySerializer}
)
class AdminUserActivityView(APIView):
    """Активность пользователей для администратора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только директор или администратор'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        today = date.today()
        week_ago = today - timedelta(days=6)
        
        # Активные пользователи (заходили сегодня)
        active_users = User.objects.filter(
            last_login__date=today
        ).values('id', 'username', 'first_name', 'last_name', 'role', 'last_login')
        active_users_data = [
            {
                'id': str(u['id']),
                'username': u['username'],
                'name': f"{u['first_name']} {u['last_name']}",
                'role': u['role'],
                'last_login': str(u['last_login']),
            }
            for u in active_users
        ]
        
        # По ролям
        users_by_role = User.objects.values('role').annotate(
            count=Count('id')
        )
        users_by_role_dict = {
            item['role']: item['count']
            for item in users_by_role
        }
        
        # Новые за неделю
        new_users = User.objects.filter(
            date_joined__date__gte=week_ago
        ).values('id', 'username', 'first_name', 'last_name', 'role', 'date_joined')
        new_users_data = [
            {
                'id': str(u['id']),
                'username': u['username'],
                'name': f"{u['first_name']} {u['last_name']}",
                'role': u['role'],
                'date_joined': str(u['date_joined']),
            }
            for u in new_users
        ]
        
        # Последний вход
        last_login = User.objects.all().values(
            'id', 'username', 'first_name', 'last_name', 'role', 'last_login'
        ).order_by('-last_login')[:20]
        last_login_data = [
            {
                'id': str(u['id']),
                'username': u['username'],
                'name': f"{u['first_name']} {u['last_name']}",
                'role': u['role'],
                'last_login': str(u['last_login']) if u['last_login'] else 'Никогда',
            }
            for u in last_login
        ]
        
        stats = {
            'active_users': active_users_data,
            'users_by_role': users_by_role_dict,
            'new_users_this_week': new_users_data,
            'last_login_by_user': last_login_data,
        }
        
        serializer = AdminUserActivitySerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/admin'],
    summary='Контроль операций для администратора',
    description='Запросы отмены, отменённые счета/платежи, изменения статусов',
    responses={200: AdminOperationsControlSerializer}
)
class AdminOperationsControlView(APIView):
    """Контроль операций для администратора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только директор или администратор'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Запросы на отмену платежей
        pending_cancellations = []
        for payment in Payment.objects.filter(
            cancellation_status=Payment.CancellationStatus.REQUESTED
        ):
            pending_cancellations.append({
                'id': str(payment.id),
                'student': str(payment.student),
                'amount': payment.amount,
                'note': payment.cancellation_note,
                'requested_by': str(payment.cancellation_requested_by),
                'requested_at': str(payment.created_at),
            })
        
        # Отменённые счета
        cancelled_invoices = []
        for inv in Invoice.objects.filter(is_cancelled=True)[:20]:
            cancelled_invoices.append({
                'id': str(inv.id),
                'student': str(inv.student),
                'amount': inv.amount,
                'cancelled_by': str(inv.cancelled_by) if inv.cancelled_by else None,
                'cancelled_at': str(inv.cancelled_at) if inv.cancelled_at else None,
                'note': inv.cancellation_note,
            })
        
        # Отменённые платежи
        cancelled_payments = []
        for payment in Payment.objects.filter(
            cancellation_status=Payment.CancellationStatus.CONFIRMED
        )[:20]:
            cancelled_payments.append({
                'id': str(payment.id),
                'student': str(payment.student),
                'amount': payment.amount,
                'cancelled_by': str(payment.cancelled_by) if payment.cancelled_by else None,
                'cancelled_at': str(payment.cancelled_at) if payment.cancelled_at else None,
            })
        
        # Изменения статусов
        status_changes = ActionLog.objects.filter(
            action=ActionLog.Action.STATUS_CHANGED
        ).select_related('user')[:20]
        status_changes_data = [
            {
                'id': str(log.id),
                'user': str(log.user),
                'entity_type': log.entity_type,
                'entity_id': str(log.entity_id),
                'payload': log.payload,
                'created_at': str(log.created_at),
            }
            for log in status_changes
        ]
        
        stats = {
            'pending_payment_cancellations': pending_cancellations,
            'cancelled_invoices': cancelled_invoices,
            'cancelled_payments': cancelled_payments,
            'status_changes': status_changes_data,
        }
        
        serializer = AdminOperationsControlSerializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['dashboards/admin'],
    summary='Пользователи для администратора',
    description='Список пользователей, активность',
    responses={200: AdminUsersStatsSerializer}
)
class AdminUsersStatsView(APIView):
    """Пользователи для администратора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только директор или администратор'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        users_list = []
        for user in User.objects.all().select_related('mentor_profile'):
            users_list.append({
                'id': str(user.id),
                'username': user.username,
                'name': f"{user.first_name} {user.last_name}",
                'email': user.email,
                'role': user.get_role_display(),
                'is_active': user.is_active,
                'mentor_profile': str(user.mentor_profile) if user.mentor_profile else None,
            })
        
        user_activity = []
        for user in User.objects.all().order_by('-last_login')[:50]:
            user_activity.append({
                'id': str(user.id),
                'username': user.username,
                'name': f"{user.first_name} {user.last_name}",
                'last_login': str(user.last_login) if user.last_login else 'Никогда',
                'logs_count': ActionLog.objects.filter(user=user).count(),
            })
        
        stats = {
            'users_list': users_list,
            'user_activity': user_activity,
        }
        
        serializer = AdminUsersStatsSerializer(stats)
        return Response(serializer.data)
