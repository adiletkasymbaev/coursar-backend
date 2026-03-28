"""
Management command для создания тестовых финансовых данных (счета и оплаты).

Использование:
    python manage.py create_test_finance_data --count 50
    python manage.py create_test_finance_data --group <group_id>
    python manage.py create_test_finance_data --overdue  # Создать только просроченные
"""

import random
from datetime import timedelta, date
from django.core.management.base import BaseCommand, CommandError
from django.utils.timezone import now
from finance.models import Invoice, Payment
from groups.models import Group, Enrollment
from people.models import Student
from accounts.models import User


class Command(BaseCommand):
    help = 'Создание тестовых финансовых данных (счета и оплаты)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=20,
            help='Количество счетов для создания (по умолчанию: 20)'
        )
        parser.add_argument(
            '--group',
            type=str,
            help='ID группы для создания счетов (если не указано, выбираются случайные)'
        )
        parser.add_argument(
            '--overdue',
            action='store_true',
            help='Создать просроченные счета'
        )
        parser.add_argument(
            '--paid',
            action='store_true',
            help='Создать оплаченные счета'
        )
        parser.add_argument(
            '--partial',
            action='store_true',
            help='Создать счета с частичной оплатой'
        )
        parser.add_argument(
            '--mixed',
            action='store_true',
            help='Создать смесь разных типов (по умолчанию)'
        )

    def handle(self, *args, **options):
        count = options['count']
        group_id = options['group']
        overdue_only = options['overdue']
        paid_only = options['paid']
        partial_only = options['partial']
        mixed = options['mixed']

        # Получаем менеджера для создания записей
        user = User.objects.filter(role__in=['manager', 'director', 'admin']).first()
        if not user:
            raise CommandError('Не найдено пользователя с ролью manager/director/admin')

        self.stdout.write(f'Используем пользователя: {user.get_full_name()}')

        # Получаем группы
        if group_id:
            try:
                groups = [Group.objects.get(id=group_id)]
            except Group.DoesNotExist:
                raise CommandError(f'Группа с ID {group_id} не найдена')
        else:
            groups = list(Group.objects.filter(
                status__in=[Group.Status.ACTIVE, Group.Status.RECRUITING]
            ).all())

        if not groups:
            raise CommandError('Нет активных групп для создания счетов')

        self.stdout.write(f'Найдено групп: {len(groups)}')

        # Собираем активные зачисления
        enrollments = list(Enrollment.objects.filter(
            group__in=groups,
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).select_related('student', 'group').all())

        if not enrollments:
            raise CommandError('Нет активных зачислений в выбранных группах')

        self.stdout.write(f'Найдено активных зачислений: {len(enrollments)}')

        # Определяем режим создания
        if mixed or not (overdue_only or paid_only or partial_only):
            modes = ['overdue', 'paid', 'partial', 'pending']
            weights = [0.3, 0.3, 0.2, 0.2]  # 30% просроченные, 30% оплаченные, 20% частичные, 20% ожидающие
        else:
            modes = []
            weights = []
            if overdue_only:
                modes.append('overdue')
                weights.append(1.0)
            if paid_only:
                modes.append('paid')
                weights.append(1.0)
            if partial_only:
                modes.append('partial')
                weights.append(1.0)

        created_count = 0
        skipped_count = 0

        for i in range(count):
            # Выбираем случайное зачисление
            enrollment = random.choice(enrollments)
            
            # Определяем тип счёта
            if modes:
                mode = random.choices(modes, weights=weights)[0]
            else:
                mode = random.choice(['overdue', 'paid', 'partial', 'pending'])

            # Генерируем даты в зависимости от режима
            if mode == 'overdue':
                # Просроченный счёт (дедлайн 1-30 дней назад)
                days_overdue = random.randint(1, 30)
                due_date = date.today() - timedelta(days=days_overdue)
                period_start = due_date - timedelta(days=20)
                period_end = due_date + timedelta(days=10)
                pay_probability = 0.3  # 30% что будет частичная оплата
            elif mode == 'paid':
                # Полностью оплаченный счёт
                days_ago = random.randint(10, 40)
                due_date = date.today() - timedelta(days=days_ago)
                period_start = due_date - timedelta(days=20)
                period_end = due_date + timedelta(days=10)
                pay_probability = 1.0  # Всегда оплачен
            elif mode == 'partial':
                # Частично оплаченный счёт
                days_overdue = random.randint(1, 20)
                due_date = date.today() - timedelta(days=days_overdue)
                period_start = due_date - timedelta(days=20)
                period_end = due_date + timedelta(days=10)
                pay_probability = 0.8  # 80% что будет частичная оплата
            else:  # pending
                # Неоплаченный счёт с дедлайном в будущем
                days_ahead = random.randint(1, 15)
                due_date = date.today() + timedelta(days=days_ahead)
                period_start = date.today()
                period_end = due_date + timedelta(days=10)
                pay_probability = 0.0  # Не оплачен

            # Проверяем, нет ли уже счёта на этот период
            existing = Invoice.objects.filter(
                enrollment=enrollment,
                period_start=period_start,
                period_end=period_end,
                is_cancelled=False
            ).exists()

            if existing:
                skipped_count += 1
                continue

            # Определяем сумму (из custom_price или default_price)
            amount = (
                enrollment.custom_price
                or enrollment.group.default_price
                or enrollment.group.course.default_price
            )

            # Создаём счёт
            invoice = Invoice.objects.create(
                enrollment=enrollment,
                student=enrollment.student,
                type=Invoice.Type.MONTHLY,
                amount=amount,
                period_start=period_start,
                period_end=period_end,
                due_date=due_date,
                note=f'Тестовый счёт ({mode})',
                created_by=user
            )

            # Создаём оплату если нужно
            if mode == 'paid':
                # Полная оплата
                payment_date = due_date - timedelta(days=random.randint(0, 5))
                Payment.objects.create(
                    invoice=invoice,
                    student=enrollment.student,
                    amount=amount,
                    paid_at=payment_date,
                    accepted_by=user
                )
            elif mode == 'partial' and random.random() < pay_probability:
                # Частичная оплата (50-80% от суммы)
                payment_amount = int(amount * random.uniform(0.5, 0.8))
                payment_date = due_date - timedelta(days=random.randint(0, 3))
                Payment.objects.create(
                    invoice=invoice,
                    student=enrollment.student,
                    amount=payment_amount,
                    paid_at=payment_date,
                    accepted_by=user
                )
            elif mode == 'overdue' and random.random() < pay_probability:
                # Частичная оплата для просроченного
                payment_amount = int(amount * random.uniform(0.3, 0.6))
                payment_date = due_date + timedelta(days=random.randint(1, 5))
                Payment.objects.create(
                    invoice=invoice,
                    student=enrollment.student,
                    amount=payment_amount,
                    paid_at=payment_date,
                    accepted_by=user
                )

            created_count += 1

            if (i + 1) % 10 == 0:
                self.stdout.write(f'Создано счетов: {i + 1}/{count}...')

        # Вывод статистики
        self.stdout.write(self.style.SUCCESS('\n✅ Готово!'))
        self.stdout.write(f'Создано счетов: {created_count}')
        self.stdout.write(f'Пропущено (дубликаты): {skipped_count}')

        # Статистика по статусам
        status_stats = {
            'overdue': Invoice.objects.filter(
                enrollment__in=enrollments,
                created_by=user
            ).filter(
                due_date__lt=date.today(),
                is_cancelled=False
            ).exclude(
                payments__isnull=False
            ).count(),
        }

        # Общая статистика
        total_invoices = Invoice.objects.filter(
            enrollment__in=enrollments,
            created_by=user
        ).count()
        
        total_payments = Payment.objects.filter(
            invoice__enrollment__in=enrollments,
            invoice__created_by=user
        ).count()

        self.stdout.write(f'\n📊 Статистика:')
        self.stdout.write(f'  Всего счетов создано: {total_invoices}')
        self.stdout.write(f'  Всего платежей создано: {total_payments}')

        # Примеры созданных счетов
        self.stdout.write(f'\n📋 Примеры созданных счетов:')
        sample_invoices = Invoice.objects.filter(
            enrollment__in=enrollments,
            created_by=user
        ).select_related('student', 'enrollment__group')[:5]

        for inv in sample_invoices:
            status = inv.status
            paid = inv.paid_amount
            remaining = inv.remaining
            overdue = inv.overdue_days
            
            self.stdout.write(
                f'  • {inv.student} | {inv.enrollment.group.name} | '
                f'{inv.amount} сом | Статус: {status} | '
                f'Оплачено: {paid} | Остаток: {remaining}' +
                (f' | Просрочка: {overdue} дн.' if overdue > 0 else '')
            )
