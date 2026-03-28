"""
Быстрое создание демонстрационных данных для одного студента.
Полезно для тестирования UI и демонстрации функционала.

Использование:
    python manage.py create_demo_student_data
"""

from datetime import timedelta, date
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from finance.models import Invoice, Payment
from groups.models import Group, Enrollment
from people.models import Student
from accounts.models import User


class Command(BaseCommand):
    help = 'Создание демонстрационных данных для тестирования UI'

    def handle(self, *args, **options):
        self.stdout.write('🎬 Создание демонстрационных данных...\n')

        # Получаем пользователя
        user = User.objects.filter(role__in=['manager', 'director', 'admin']).first()
        if not user:
            self.stdout.write(self.style.ERROR('❌ Нет пользователя с подходящей ролью'))
            return

        # Получаем первую активную группу
        group = Group.objects.filter(
            status__in=[Group.Status.ACTIVE, Group.Status.RECRUITING]
        ).first()

        if not group:
            self.stdout.write(self.style.ERROR('❌ Нет активных групп'))
            return

        # Получаем первого студента из группы
        enrollment = Enrollment.objects.filter(
            group=group,
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).select_related('student').first()

        if not enrollment:
            self.stdout.write(self.style.ERROR('❌ Нет активных студентов'))
            return

        student = enrollment.student
        amount = (
            enrollment.custom_price
            or group.default_price
            or group.course.default_price
        )

        self.stdout.write(f'Студент: {student.last_name} {student.first_name}')
        self.stdout.write(f'Группа: {group.name}')
        self.stdout.write(f'Сумма: {amount} сом\n')

        # Очищаем старые тестовые данные для этого студента
        Invoice.objects.filter(student=student, note__startswith='[DEMO]').delete()

        # Создаём демонстрационные счета

        # 1. Счёт с большой просрочкой (30 дней)
        self._create_invoice(
            enrollment, student, amount,
            days_overdue=30, paid=0,
            user=user, label='[DEMO] Большая просрочка'
        )

        # 2. Счёт со средней просрочкой (15 дней)
        self._create_invoice(
            enrollment, student, amount,
            days_overdue=15, paid=0,
            user=user, label='[DEMO] Средняя просрочка'
        )

        # 3. Счёт с небольшой просрочкой (5 дней)
        self._create_invoice(
            enrollment, student, amount,
            days_overdue=5, paid=int(amount * 0.5),
            user=user, label='[DEMO] Частичная оплата'
        )

        # 4. Текущий счёт (дедлайн через 5 дней)
        self._create_invoice(
            enrollment, student, amount,
            days_until_due=5, paid=0,
            user=user, label='[DEMO] Текущий счёт'
        )

        # 5. Оплаченный счёт за прошлый месяц
        self._create_invoice(
            enrollment, student, amount,
            days_ago=40, paid=amount,
            user=user, label='[DEMO] Оплачен'
        )

        self.stdout.write(self.style.SUCCESS('\n✅ Демонстрационные данные созданы!'))
        
        # Выводим сводку
        self.stdout.write('\n📊 Счета студента:')
        invoices = Invoice.objects.filter(
            student=student,
            note__startswith='[DEMO]'
        ).order_by('-due_date')

        for inv in invoices:
            emoji = '🔴' if inv.status == 'overdue' else '⏳' if inv.status == 'pending' else '✅'
            self.stdout.write(
                f'  {emoji} {inv.period_start} — {inv.period_end} | '
                f'Дедлайн: {inv.due_date} | '
                f'{inv.amount} сом | Оплачено: {inv.paid_amount} | '
                f'Остаток: {inv.remaining}' +
                (f' | ⚠️ Просрочка: {inv.overdue_days} дн.' if inv.overdue_days > 0 else '')
            )

    def _create_invoice(self, enrollment, student, amount, days_overdue=None, days_until_due=None, days_ago=None, paid=0, user=None, label=''):
        """Создать счёт с заданными параметрами"""
        
        if days_overdue:
            due_date = date.today() - timedelta(days=days_overdue)
            period_start = due_date - timedelta(days=20)
            period_end = due_date + timedelta(days=10)
        elif days_until_due:
            due_date = date.today() + timedelta(days=days_until_due)
            period_start = date.today()
            period_end = due_date + timedelta(days=10)
        elif days_ago:
            due_date = date.today() - timedelta(days=days_ago)
            period_start = due_date - timedelta(days=20)
            period_end = due_date + timedelta(days=10)
        else:
            due_date = date.today()
            period_start = date.today() - timedelta(days=10)
            period_end = date.today() + timedelta(days=20)

        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=amount,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            note=label,
            created_by=user
        )

        if paid > 0:
            payment_date = due_date - timedelta(days=min(5, days_overdue or 0)) if days_overdue else date.today()
            Payment.objects.create(
                invoice=invoice,
                student=student,
                amount=paid,
                paid_at=payment_date,
                accepted_by=user,
                note='Демо платёж'
            )

        return invoice
