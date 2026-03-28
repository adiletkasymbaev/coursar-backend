"""
Management command для создания комплексных тестовых финансовых данных.
Создаёт счета и оплаты для всех активных студентов с разными сценариями.

Использование:
    python manage.py seed_finance
"""

import random
from datetime import timedelta, date
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from finance.models import Invoice, Payment
from groups.models import Group, Enrollment
from people.models import Student
from accounts.models import User


class Command(BaseCommand):
    help = 'Создание комплексных тестовых финансовых данных'

    def handle(self, *args, **options):
        self.stdout.write('🚀 Запуск генерации тестовых финансовых данных...\n')

        # Получаем пользователя
        user = User.objects.filter(role__in=['manager', 'director', 'admin']).first()
        if not user:
            self.stdout.write(self.style.ERROR('❌ Нет пользователя с подходящей ролью'))
            return

        self.stdout.write(f'👤 Используем пользователя: {user.get_full_name()}\n')

        # Получаем все активные группы
        groups = list(Group.objects.filter(
            status__in=[Group.Status.ACTIVE, Group.Status.RECRUITING]
        ).prefetch_related('enrollments').all())

        if not groups:
            self.stdout.write(self.style.ERROR('❌ Нет активных групп'))
            return

        self.stdout.write(f'📚 Найдено групп: {len(groups)}\n')

        total_created = 0
        total_payments = 0

        for group in groups:
            self.stdout.write(f'\n📁 Группа: {group.name}')
            
            enrollments = list(Enrollment.objects.filter(
                group=group,
                status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
            ).select_related('student').all())

            if not enrollments:
                self.stdout.write('  └─ Нет активных студентов')
                continue

            self.stdout.write(f'  └─ Студентов: {len(enrollments)}')

            # Для каждого студента создаём разные сценарии
            for enrollment in enrollments:
                student = enrollment.student
                amount = (
                    enrollment.custom_price
                    or group.default_price
                    or group.course.default_price
                )

                # Сценарий 1: Текущий месяц (ожидает оплаты)
                self._create_invoice_for_period(
                    enrollment, student, amount,
                    period_name='текущий',
                    days_from_now=0,
                    user=user
                )
                total_created += 1

                # Сценарий 2: Прошлый месяц (просрочен или оплачен)
                scenario = random.choice(['overdue', 'paid', 'partial'])
                if scenario == 'overdue':
                    self._create_overdue_invoice(
                        enrollment, student, amount,
                        days_overdue=random.randint(5, 25),
                        user=user
                    )
                    total_created += 1
                elif scenario == 'paid':
                    self._create_paid_invoice(
                        enrollment, student, amount,
                        days_ago=random.randint(30, 50),
                        user=user
                    )
                    total_created += 1
                    total_payments += 1
                else:  # partial
                    self._create_partial_invoice(
                        enrollment, student, amount,
                        days_overdue=random.randint(3, 15),
                        user=user
                    )
                    total_created += 1
                    total_payments += 1

                # Сценарий 3: Ещё один месяц назад (для истории)
                if random.random() > 0.5:
                    self._create_paid_invoice(
                        enrollment, student, amount,
                        days_ago=random.randint(60, 90),
                        user=user
                    )
                    total_created += 1
                    total_payments += 1

        # Вывод статистики
        self.stdout.write(self.style.SUCCESS('\n✅ Готово!\n'))
        self.stdout.write('📊 Итоговая статистика:')
        self.stdout.write(f'  Всего счетов создано: {total_created}')
        self.stdout.write(f'  Всего платежей создано: {total_payments}')

        # Статистика по статусам
        self.stdout.write('\n📋 Статусы счетов:')
        
        invoices = Invoice.objects.all()
        status_counts = {
            'pending': invoices.filter(
                is_cancelled=False,
                due_date__gte=date.today()
            ).count(),
            'overdue': invoices.filter(
                is_cancelled=False,
                due_date__lt=date.today()
            ).exclude(
                payments__isnull=False
            ).count(),
        }

        # Считаем оплаченные и частичные через Python
        all_invoices = Invoice.objects.filter(is_cancelled=False).all()
        paid_count = sum(1 for inv in all_invoices if inv.status == 'closed')
        partial_count = sum(1 for inv in all_invoices if inv.status == 'partial')

        self.stdout.write(f'  ⏳ Ожидает оплаты: {status_counts["pending"]}')
        self.stdout.write(f'  🔴 Просрочено: {status_counts["overdue"]}')
        self.stdout.write(f'  ✅ Оплачено: {paid_count}')
        self.stdout.write(f'  🟡 Частично оплачено: {partial_count}')

        # Примеры
        self.stdout.write('\n📋 Примеры счетов:')
        sample = Invoice.objects.select_related(
            'student', 'enrollment__group'
        ).order_by('-created_at')[:10]

        for inv in sample:
            emoji = self._get_status_emoji(inv.status)
            self.stdout.write(
                f'  {emoji} {inv.student.last_name} {inv.student.first_name} | '
                f'{inv.enrollment.group.name} | {inv.amount} сом | '
                f'Статус: {inv.status} | Оплачено: {inv.paid_amount} | '
                f'Остаток: {inv.remaining}' +
                (f' | ⚠️ Просрочка: {inv.overdue_days} дн.' if inv.overdue_days > 0 else '')
            )

    def _create_invoice_for_period(self, enrollment, student, amount, period_name, days_from_now, user):
        """Создать счёт для периода"""
        if period_name == 'текущий':
            period_start = date.today().replace(day=1)
            period_end = date.today().replace(day=28) + timedelta(days=4)
            period_end = period_end.replace(day=1) - timedelta(days=1)
            due_date = period_start + timedelta(days=10)
        else:
            period_start = date.today() - timedelta(days=days_from_now)
            period_end = period_start + timedelta(days=30)
            due_date = period_start + timedelta(days=10)

        # Проверяем дубликаты
        if Invoice.objects.filter(
            enrollment=enrollment,
            period_start=period_start,
            is_cancelled=False
        ).exists():
            return

        Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=amount,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            period_month=period_start.strftime('%Y-%m'),  # Добавляем period_month
            note=f'Счёт за {period_start.strftime("%B %Y")}',
            created_by=user
        )

    def _create_overdue_invoice(self, enrollment, student, amount, days_overdue, user):
        """Создать просроченный счёт"""
        due_date = date.today() - timedelta(days=days_overdue)
        period_start = due_date - timedelta(days=20)
        period_end = due_date + timedelta(days=10)

        Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=amount,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            period_month=period_start.strftime('%Y-%m'),
            note=f'Просроченный счёт ({days_overdue} дней)',
            created_by=user
        )

    def _create_paid_invoice(self, enrollment, student, amount, days_ago, user):
        """Создать полностью оплаченный счёт"""
        due_date = date.today() - timedelta(days=days_ago)
        period_start = due_date - timedelta(days=20)
        period_end = due_date + timedelta(days=10)
        payment_date = due_date - timedelta(days=random.randint(0, 5))

        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=amount,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            period_month=period_start.strftime('%Y-%m'),
            note='Оплаченный счёт',
            created_by=user
        )

        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=amount,
            paid_at=payment_date,
            accepted_by=user,
            note='Автоматически созданный платёж'
        )

    def _create_partial_invoice(self, enrollment, student, amount, days_overdue, user):
        """Создать счёт с частичной оплатой"""
        due_date = date.today() - timedelta(days=days_overdue)
        period_start = due_date - timedelta(days=20)
        period_end = due_date + timedelta(days=10)
        payment_amount = int(amount * random.uniform(0.3, 0.7))
        payment_date = due_date - timedelta(days=random.randint(0, 3))

        invoice = Invoice.objects.create(
            enrollment=enrollment,
            student=student,
            type=Invoice.Type.MONTHLY,
            amount=amount,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            period_month=period_start.strftime('%Y-%m'),
            note=f'Частично оплачен ({payment_amount}/{amount})',
            created_by=user
        )

        Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=payment_amount,
            paid_at=payment_date,
            accepted_by=user,
            note=f'Частичная оплата ({payment_amount} из {amount} сом)'
        )

    def _get_status_emoji(self, status):
        """Вернуть emoji для статуса"""
        emojis = {
            'pending': '⏳',
            'overdue': '🔴',
            'partial': '🟡',
            'closed': '✅',
            'cancelled': '❌'
        }
        return emojis.get(status, '•')
