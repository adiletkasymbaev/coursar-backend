from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room
from groups.models import Group, Enrollment
from finance.models import Invoice, Payment, Expense, Income
from attendance.models import Attendance
from audit.models import ActionLog


class Command(BaseCommand):
    help = 'Очищает базу данных от тестовых данных, созданных командой seed_data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Подтверждение очистки (обязательный флаг)',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.ERROR(
                    '⚠️  Для подтверждения очистки используйте флаг --confirm'
                )
            )
            self.stdout.write(
                self.style.WARNING(
                    '\nПример использования:\n'
                    '    python manage.py clear_data --confirm\n'
                )
            )
            return

        self.stdout.write(self.style.WARNING('⚠️  Начинаем очистку базы данных...\n'))
        
        # Считаем количество записей до очистки
        stats_before = {
            'action_logs': ActionLog.objects.count(),
            'attendances': Attendance.objects.count(),
            'incomes': Income.objects.count(),
            'expenses': Expense.objects.count(),
            'payments': Payment.objects.count(),
            'invoices': Invoice.objects.count(),
            'enrollments': Enrollment.objects.count(),
            'groups': Group.objects.count(),
            'students': Student.objects.count(),
            'mentors': Mentor.objects.count(),
            'rooms': Room.objects.count(),
            'courses': Course.objects.count(),
        }

        # Очищаем в порядке, обратном созданию (из-за foreign keys)

        # 1. Логи действий
        self.stdout.write('🗑️  Удаляем логи действий...')
        ActionLog.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["action_logs"]} логов')

        # 2. Посещаемость
        self.stdout.write('🗑️  Удаляем посещаемость...')
        Attendance.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["attendances"]} записей')

        # 3. Доходы
        self.stdout.write('🗑️  Удаляем доходы...')
        Income.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["incomes"]} доходов')

        # 4. Расходы
        self.stdout.write('🗑️  Удаляем расходы...')
        Expense.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["expenses"]} расходов')

        # 5. Платежи
        self.stdout.write('🗑️  Удаляем платежи...')
        Payment.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["payments"]} платежей')

        # 6. Счета
        self.stdout.write('🗑️  Удаляем счета...')
        Invoice.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["invoices"]} счетов')

        # 7. Зачисления
        self.stdout.write('🗑️  Удаляем зачисления...')
        Enrollment.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["enrollments"]} зачислений')

        # 8. Группы
        self.stdout.write('🗑️  Удаляем группы...')
        Group.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["groups"]} групп')

        # 9. Студенты
        self.stdout.write('🗑️  Удаляем студентов...')
        Student.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["students"]} студентов')

        # 10. Менторы
        self.stdout.write('🗑️  Удаляем менторов...')
        Mentor.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["mentors"]} менторов')

        # 11. Кабинеты
        self.stdout.write('🗑️  Удаляем кабинеты...')
        Room.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["rooms"]} кабинетов')

        # 12. Курсы
        self.stdout.write('🗑️  Удаляем курсы...')
        Course.objects.all().delete()
        self.stdout.write(f'   ✓ Удалено {stats_before["courses"]} курсов')

        # Пользователей не удаляем - они могут понадобиться

        self.stdout.write(self.style.SUCCESS('\n✅ База данных успешно очищена!'))
        self.stdout.write(self.style.WARNING(
            '\n💡 Теперь можно запустить seed_data заново:\n'
            '   python manage.py seed_data\n'
        ))
