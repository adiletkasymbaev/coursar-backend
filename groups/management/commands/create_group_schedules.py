from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_time
from groups.models import Group, Schedule


class Command(BaseCommand):
    help = 'Создаёт расписания для нескольких групп'

    def add_arguments(self, parser):
        parser.add_argument(
            '--group-ids',
            nargs='+',
            type=str,
            help='UUID групп, для которых создать расписание',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Создать расписания для всех активных групп',
        )
        parser.add_argument(
            '--day',
            type=str,
            default='monday',
            choices=['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'],
            help='День недели (по умолчанию monday)',
        )
        parser.add_argument(
            '--start-time',
            type=str,
            default='09:00',
            help='Время начала занятия (по умолчанию 09:00)',
        )
        parser.add_argument(
            '--end-time',
            type=str,
            default='10:30',
            help='Время окончания занятия (по умолчанию 10:30)',
        )
        parser.add_argument(
            '--multiple-days',
            nargs='+',
            type=str,
            choices=['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'],
            help='Несколько дней недели для расписания',
        )
        parser.add_argument(
            '--note',
            type=str,
            default='',
            help='Примечание к расписанию',
        )

    def handle(self, *args, **options):
        if options['all']:
            groups = Group.objects.filter(status='active')
            self.stdout.write(self.style.WARNING(f'Выбраны все активные группы ({groups.count()})'))
        elif options['group_ids']:
            groups = Group.objects.filter(id__in=options['group_ids'])
            self.stdout.write(self.style.WARNING(f'Выбрано групп: {groups.count()}'))
        else:
            self.stdout.write(self.style.ERROR('Укажите --all или --group-ids'))
            return

        if not groups.exists():
            self.stdout.write(self.style.ERROR('Группы не найдены'))
            return

        days = options['multiple_days'] or [options['day']]
        start_time = parse_time(options['start_time'])
        end_time = parse_time(options['end_time'])
        note = options['note']

        if not start_time or not end_time:
            self.stdout.write(self.style.ERROR('Неверный формат времени'))
            return

        created_count = 0
        skipped_count = 0

        for group in groups:
            for day in days:
                existing = Schedule.objects.filter(
                    group=group,
                    day_of_week=day,
                    start_time=start_time,
                    end_time=end_time,
                    is_active=True,
                ).exists()

                if existing:
                    skipped_count += 1
                    self.stdout.write(
                        f'  Пропущено: {group.name} — {day} {start_time}-{end_time} (уже существует)'
                    )
                    continue

                schedule = Schedule.objects.create(
                    group=group,
                    day_of_week=day,
                    start_time=start_time,
                    end_time=end_time,
                    note=note,
                    is_active=True,
                )
                created_count += 1
                self.stdout.write(
                    f'  Создано: {group.name} — {day} {start_time}-{end_time}'
                )

        self.stdout.write(self.style.SUCCESS(
            f'\nИтого: создано {created_count}, пропущено {skipped_count}'
        ))
