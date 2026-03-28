"""
Management-команда для наполнения базы реалистичными прибыльными финансовыми данными.

Генерирует:
- Счета (Invoices) с высокой оплатой
- Платежи (Payments) с хорошим процентом оплаты
- Расходы (Expenses) с разумным балансом
- Доходы (Income) из различных источников

Использование:
    python manage.py fill_finance_data
"""

from django.core.management.base import BaseCommand
from django.db import models
from django.utils.timezone import now, timedelta
from datetime import date, timedelta as td
import random

from finance.models import Invoice, Payment, Expense, Income
from people.models import Student, Mentor
from groups.models import Group, Enrollment
from accounts.models import User
from catalog.models import Course


class Command(BaseCommand):
    help = 'Наполняет базу реалистичными прибыльными финансовыми данными'

    def add_arguments(self, parser):
        parser.add_argument(
            '--months',
            type=int,
            default=6,
            help='Количество месяцев для генерации данных (по умолчанию 6)'
        )
        parser.add_argument(
            '--students',
            type=int,
            default=50,
            help='Количество студентов для генерации (по умолчанию 50)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Удалить все существующие финансовые данные перед генерацией'
        )

    def handle(self, *args, **options):
        months_count = options['months']
        students_count = options['students']
        clear_data = options['clear']

        if clear_data:
            self.stdout.write('Очистка существующих финансовых данных...')
            Payment.objects.all().delete()
            Invoice.objects.all().delete()
            Income.objects.all().delete()
            Expense.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Данные очищены'))

        # Получаем или создаём пользователя для создания записей
        user, created = User.objects.get_or_create(
            username='system_finance',
            defaults={
                'email': 'finance@system.local',
                'role': User.Role.DIRECTOR,
                'is_staff': True
            }
        )
        if created:
            user.set_password('SystemFinance123!')
            user.save()
            self.stdout.write(f'Создан пользователь: {user.username}')

        # Проверяем наличие студентов
        if Student.objects.count() == 0:
            self.stdout.write(self.style.WARNING(
                'В базе нет студентов. Сначала создайте студентов, группы и зачисления.'
            ))
            return

        # Получаем всех студентов
        students = list(Student.objects.all()[:students_count])
        if not students:
            self.stdout.write(self.style.ERROR('Не удалось получить студентов'))
            return

        # Получаем или создаём ментора для индивидуальных занятий
        mentor, _ = Mentor.objects.get_or_create(
            full_name='Системный ментор',
            defaults={'phone': '+996000000000'}
        )

        # Получаем активные группы
        active_groups = list(Group.objects.filter(status=Group.Status.ACTIVE))
        
        # Получаем или создаём курсы для групп
        if not active_groups:
            self.stdout.write(self.style.WARNING(
                'Нет активных групп. Создайте хотя бы одну активную группу.'
            ))
            course, _ = Course.objects.get_or_create(
                name='Python-разработчик',
                defaults={
                    'default_price': 5000,
                    'duration_months': 12
                }
            )
            # Создадим тестовую группу
            from catalog.models import Room
            room, _ = Room.objects.get_or_create(
                name='Аудитория 101',
                defaults={'capacity': 15}
            )
            group = Group.objects.create(
                course=course,
                mentor=mentor,
                room=room,
                name='Python-2024',
                default_price=5000,
                max_students=15,
                started_at=date.today() - td(days=30),
                status=Group.Status.ACTIVE
            )
            active_groups = [group]
            self.stdout.write('Создана тестовая группа')

        # Даты периода генерации
        end_date = date.today()
        start_date = end_date - td(days=months_count * 30)

        self.stdout.write(f'Генерация данных за период: {start_date} — {end_date}')
        self.stdout.write(f'Студентов участвует: {len(students)}')

        # ==================== ГЕНЕРАЦИЯ СЧЕТОВ И ПЛАТЕЖЕЙ ====================
        self.stdout.write('\n📊 Генерация счетов и платежей...')

        total_invoiced = 0
        total_paid = 0
        
        # Получаем все активные зачисления
        active_enrollments = list(Enrollment.objects.filter(
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).select_related('group', 'group__course'))
        
        if not active_enrollments:
            self.stdout.write(self.style.ERROR(
                'Нет активных зачислений. Создайте зачисления студентов в группы.'
            ))
            return

        for student in students:
            # Получаем зачисления этого студента
            student_enrollments = [e for e in active_enrollments if e.student_id == student.id]
            
            # Определяем количество счетов для студента (2-6 за период)
            num_invoices = random.randint(2, 6)

            for i in range(num_invoices):
                # Случательная дата в пределах периода
                days_offset = random.randint(0, (end_date - start_date).days)
                period_start = start_date + td(days=days_offset)
                period_end = period_start + td(days=30)
                due_date = period_start + td(days=10)

                # Выбираем тип счёта
                if random.random() < 0.15:  # 15% - индивидуальные занятия
                    invoice_type = Invoice.Type.INDIVIDUAL
                    amount = random.randint(800, 1500)
                    enrollment = None  # Для индивидуальных нет зачисления
                else:  # 85% - ежемесячная оплата
                    invoice_type = Invoice.Type.MONTHLY
                    # Разные ценовые категории для реалистичности
                    amount = random.choice([3500, 4000, 4500, 5000, 5500, 6000])
                    # Привязываем к случайному зачислению студента
                    enrollment = random.choice(student_enrollments) if student_enrollments else None

                # Создаём счёт
                invoice = Invoice.objects.create(
                    student=student,
                    enrollment=enrollment,
                    type=invoice_type,
                    amount=amount,
                    period_start=period_start,
                    period_end=period_end,
                    due_date=due_date,
                    created_by=user,
                    note=f'Оплата за период {period_start.strftime("%d.%m.%Y")} - {period_end.strftime("%d.%m.%Y")}'
                )
                
                total_invoiced += amount
                
                # ==================== ГЕНЕРАЦИЯ ПЛАТЕЖЕЙ ====================
                # 92% вероятность оплаты счёта (реалистичный высокий процент)
                if random.random() < 0.92:
                    # Определяем сумму платежа (80% - полная оплата, 20% - частичная)
                    if random.random() < 0.80:
                        payment_amount = amount  # Полная оплата
                    else:
                        payment_amount = random.randint(int(amount * 0.7), int(amount * 0.95))
                    
                    # Дата платежа (между созданием счёта и due_date или немного после)
                    payment_date = period_start + td(days=random.randint(1, 15))
                    if payment_date > end_date:
                        payment_date = end_date - td(days=random.randint(0, 5))
                    
                    Payment.objects.create(
                        invoice=invoice,
                        student=student,
                        amount=payment_amount,
                        paid_at=payment_date,
                        accepted_by=user
                    )
                    
                    total_paid += payment_amount

        self.stdout.write(self.style.SUCCESS(
            f'✓ Создано счетов: {Invoice.objects.count()}, на сумму: {total_invoiced:,} сом'
        ))
        self.stdout.write(self.style.SUCCESS(
            f'✓ Создано платежей: {Payment.objects.count()}, на сумму: {total_paid:,} сом'
        ))

        # ==================== ДОБАВЛЕНИЕ ДОЛЖНИКОВ ====================
        self.stdout.write('\n⚠️  Добавление должников...')
        
        # Выбираем 3-4 случайных студентов для создания просроченных счетов
        debtors_count = random.randint(3, 4)
        debtor_students = random.sample(students, min(debtors_count, len(students)))
        
        for student in debtor_students:
            # Получаем зачисления студента
            student_enrollments = [e for e in active_enrollments if e.student_id == student.id]
            enrollment = random.choice(student_enrollments) if student_enrollments else None
            
            # Создаём просроченный счёт
            period_start = end_date - td(days=45)  # 45 дней назад
            period_end = period_start + td(days=30)
            due_date = period_start + td(days=10)  # Срок оплаты прошёл
            
            amount = random.choice([3500, 4000, 4500, 5000])
            
            invoice = Invoice.objects.create(
                student=student,
                enrollment=enrollment,
                type=Invoice.Type.MONTHLY,
                amount=amount,
                period_start=period_start,
                period_end=period_end,
                due_date=due_date,
                created_by=user,
                note=f'Просроченный счёт за период {period_start.strftime("%d.%m.%Y")} - {period_end.strftime("%d.%m.%Y")}'
            )
            
            # Создаём небольшой частичный платёж (10-30% от суммы)
            partial_payment = random.randint(int(amount * 0.1), int(amount * 0.3))
            payment_date = due_date + td(days=random.randint(1, 10))
            
            Payment.objects.create(
                invoice=invoice,
                student=student,
                amount=partial_payment,
                paid_at=payment_date,
                accepted_by=user
            )
            
            total_invoiced += amount
            total_paid += partial_payment
        
        self.stdout.write(self.style.SUCCESS(
            f'✓ Добавлено должников: {len(debtor_students)}'
        ))

        # ==================== ГЕНЕРАЦИЯ РАСХОДОВ ====================
        self.stdout.write('\n💰 Генерация расходов...')
        
        expense_categories = [
            (Expense.Category.SALARY, 4000, 8000),        # Зарплата (основной расход)
            (Expense.Category.RENT, 3000, 6000),          # Аренда
            (Expense.Category.UTILITY, 400, 1000),        # Коммунальные
            (Expense.Category.SOFTWARE, 300, 800),        # ПО и сервисы
            (Expense.Category.SUPPLY, 200, 600),          # Расходники
            (Expense.Category.MARKETING, 800, 2000),      # Маркетинг
            (Expense.Category.EQUIPMENT, 1000, 3000),     # Оборудование (периодически)
            (Expense.Category.TRAINING, 500, 1500),       # Обучение сотрудников
            (Expense.Category.TAXES, 1000, 2500),         # Налоги
            (Expense.Category.FOOD, 300, 800),            # Питание
            (Expense.Category.TRANSPORT, 200, 500),       # Транспорт
            (Expense.Category.MAINTENANCE, 300, 800),     # Обслуживание
        ]
        
        total_expenses = 0
        current_date = start_date
        
        while current_date <= end_date:
            # Каждый месяц генерируем основные расходы
            if current_date.day <= 5:  # Первые 5 дней месяца
                for category, min_amt, max_amt in expense_categories:
                    # Некоторые расходы не каждый месяц (ещё реже)
                    if category == Expense.Category.EQUIPMENT and random.random() < 0.9:
                        continue
                    if category == Expense.Category.TRAINING and random.random() < 0.85:
                        continue
                    if category == Expense.Category.MARKETING and random.random() < 0.6:
                        continue
                    if category == Expense.Category.MAINTENANCE and random.random() < 0.7:
                        continue
                    if category == Expense.Category.FOOD and random.random() < 0.5:
                        continue
                    if category == Expense.Category.TRANSPORT and random.random() < 0.6:
                        continue
                    if category == Expense.Category.SOFTWARE and random.random() < 0.3:
                        continue
                    if category == Expense.Category.SUPPLY and random.random() < 0.4:
                        continue
                    
                    amount = random.randint(min_amt, max_amt)
                    expense_date = current_date + td(days=random.randint(0, 4))
                    
                    if expense_date <= end_date:
                        description = self._get_expense_description(category)
                        Expense.objects.create(
                            category=category,
                            amount=amount,
                            description=description,
                            expense_date=expense_date,
                            created_by=user
                        )
                        total_expenses += amount
            
            current_date += td(days=1)

        self.stdout.write(self.style.SUCCESS(
            f'✓ Создано расходов: {Expense.objects.count()}, на сумму: {total_expenses:,} сом'
        ))

        # ==================== ГЕНЕРАЦИЯ ДОХОДОВ ====================
        self.stdout.write('\n💵 Генерация прочих доходов...')
        
        income_types = [
            (Income.Type.BOOK_SALE, 400, 1000, 'Продажа учебного пособия'),
            (Income.Type.MATERIAL_SALE, 300, 800, 'Продажа учебных материалов'),
            (Income.Type.INDIVIDUAL_CONSULTATION, 1500, 3000, 'Индивидуальная консультация'),
            (Income.Type.CORPORATE_TRAINING, 20000, 45000, 'Корпоративное обучение'),
            (Income.Type.DONATION, 8000, 35000, 'Благодарственное пожертвование'),
        ]
        
        total_income = 0
        
        # Генерируем больше доходов (25-45 за период)
        num_incomes = random.randint(25, 45)
        for _ in range(num_incomes):
            income_type, min_amt, max_amt, base_desc = random.choice(income_types)
            amount = random.randint(min_amt, max_amt)
            income_date = start_date + td(days=random.randint(0, (end_date - start_date).days))
            
            # Для некоторых доходов выбираем случайного студента
            student = random.choice(students) if random.random() < 0.6 else None
            
            Income.objects.create(
                type=income_type,
                amount=amount,
                description=f'{base_desc}. {self._get_income_details(income_type)}',
                income_date=income_date,
                student=student,
                created_by=user
            )
            total_income += amount

        self.stdout.write(self.style.SUCCESS(
            f'✓ Создано доходов: {Income.objects.count()}, на сумму: {total_income:,} сом'
        ))

        # ==================== ФИНАЛЬНАЯ СТАТИСТИКА ====================
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('📈 ФИНАЛЬНАЯ ФИНАНСОВАЯ СТАТИСТИКА'))
        self.stdout.write('='*60)
        
        # Пересчитываем итоговые суммы
        total_invoiced = Invoice.objects.aggregate(sum=models.Sum('amount'))['sum'] or 0
        total_paid = Payment.objects.filter(
            cancellation_status=Payment.CancellationStatus.NONE
        ).aggregate(sum=models.Sum('amount'))['sum'] or 0
        total_expenses = Expense.objects.aggregate(sum=models.Sum('amount'))['sum'] or 0
        total_income = Income.objects.aggregate(sum=models.Sum('amount'))['sum'] or 0
        
        net_profit = total_paid + total_income - total_expenses
        profit_margin = (net_profit / total_invoiced * 100) if total_invoiced > 0 else 0
        
        # Статусы счетов
        invoices = Invoice.objects.filter(is_cancelled=False)
        closed_count = sum(1 for inv in invoices if inv.status == 'closed')
        pending_count = sum(1 for inv in invoices if inv.status == 'pending')
        partial_count = sum(1 for inv in invoices if inv.status == 'partial')
        overdue_count = sum(1 for inv in invoices if inv.status == 'overdue')
        
        self.stdout.write(f'\n💳 СЧЕТА:')
        self.stdout.write(f'   Всего счетов: {invoices.count()}')
        self.stdout.write(f'   Общая сумма: {total_invoiced:,} сом')
        self.stdout.write(f'   Оплачено полностью: {closed_count}')
        self.stdout.write(f'   Ожидает оплаты: {pending_count}')
        self.stdout.write(f'   Частично оплачено: {partial_count}')
        self.stdout.write(f'   Просрочено: {overdue_count}')
        
        self.stdout.write(f'\n💰 ПЛАТЕЖИ:')
        self.stdout.write(f'   Всего платежей: {Payment.objects.count()}')
        self.stdout.write(f'   Общая сумма оплат: {total_paid:,} сом')
        self.stdout.write(f'   Процент оплаты: {(total_paid/total_invoiced*100) if total_invoiced else 0:.1f}%')
        
        self.stdout.write(f'\n📉 РАСХОДЫ:')
        self.stdout.write(f'   Всего расходов: {Expense.objects.count()}')
        self.stdout.write(f'   Общая сумма: {total_expenses:,} сом')
        
        self.stdout.write(f'\n📈 ДОХОДЫ (прочие):')
        self.stdout.write(f'   Всего доходов: {Income.objects.count()}')
        self.stdout.write(f'   Общая сумма: {total_income:,} сом')
        
        self.stdout.write(f'\n' + '='*60)
        self.stdout.write(self.style.SUCCESS(f'💵 ЧИСТАЯ ПРИБЫЛЬ: {net_profit:,} сом'))
        self.stdout.write(self.style.SUCCESS(f'📊 Рентабельность: {profit_margin:.1f}%'))
        self.stdout.write('='*60)

    def _get_expense_description(self, category):
        """Возвращает реалистичное описание расхода"""
        descriptions = {
            Expense.Category.SALARY: [
                'Зарплата преподавательского состава',
                'Зарплата административного персонала',
                'Премии сотрудникам по итогам месяца',
                'Зарплата технического персонала',
            ],
            Expense.Category.RENT: [
                'Аренда учебного помещения',
                'Аренда офиса',
                'Аренда конференц-зала',
            ],
            Expense.Category.UTILITY: [
                'Оплата электроэнергии',
                'Оплата воды и канализации',
                'Оплата интернета и связи',
                'Оплата отопления',
            ],
            Expense.Category.SOFTWARE: [
                'Подписка на образовательные платформы',
                'Лицензии на ПО',
                'Подписка на облачные сервисы',
                'CRM-система',
            ],
            Expense.Category.SUPPLY: [
                'Канцелярские товары',
                'Бумага и картриджи',
                'Учебные материалы',
                'Расходные материалы',
            ],
            Expense.Category.MARKETING: [
                'Реклама в социальных сетях',
                'Контекстная реклама',
                'Печатная продукция',
                'Продвижение сайта',
            ],
            Expense.Category.EQUIPMENT: [
                'Закупка компьютерного оборудования',
                'Проектор и экран',
                'Мебель для аудиторий',
                'Оргтехника',
            ],
            Expense.Category.TRAINING: [
                'Курсы повышения квалификации',
                'Тренинги для преподавателей',
                'Конференции и семинары',
            ],
            Expense.Category.TAXES: [
                'Налоговые отчисления',
                'Социальные взносы',
                'НДФЛ',
            ],
            Expense.Category.FOOD: [
                'Кофе и чай для сотрудников',
                'Обеды для персонала',
                'Вода и напитки',
            ],
            Expense.Category.TRANSPORT: [
                'Транспортные расходы',
                'ГСМ',
                'Такси для сотрудников',
            ],
            Expense.Category.MAINTENANCE: [
                'Техническое обслуживание оборудования',
                'Ремонт помещений',
                'Уборка помещений',
            ],
            Expense.Category.OTHER: ['Прочие расходы'],
        }
        return random.choice(descriptions.get(category, ['Расход']))

    def _get_income_details(self, income_type):
        """Возвращает детали для дохода"""
        details = {
            Income.Type.BOOK_SALE: [
                'Python для начинающих',
                'Django в примерах',
                'Алгоритмы и структуры данных',
                'JavaScript с нуля',
            ],
            Income.Type.MATERIAL_SALE: [
                'Рабочие тетради',
                'Методические пособия',
                'Чек-листы и шпаргалки',
            ],
            Income.Type.INDIVIDUAL_CONSULTATION: [
                'Консультация по проекту',
                'Разбор домашнего задания',
                'Карьерная консультация',
            ],
            Income.Type.CORPORATE_TRAINING: [
                'Корпоративный курс по Python',
                'Обучение команды разработке',
                'Тренинг для IT-специалистов',
            ],
            Income.Type.DONATION: [
                'От благодарного студента',
                'От партнёра программы',
                'Спонсорская поддержка',
            ],
        }
        return random.choice(details.get(income_type, ['']))
