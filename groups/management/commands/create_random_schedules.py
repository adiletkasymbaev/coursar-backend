from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_time
import random
from groups.models import Group, Schedule


class Command(BaseCommand):
    help = 'Создаёт случайные расписания для всех групп'

    DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']

    TIME_SLOTS = [
        ('09:00', '10:30'),
        ('10:45', '12:15'),
        ('13:00', '14:30'),
        ('14:45', '16:15'),
        ('16:30', '18:00'),
        ('18:15', '19:45'),
    ]

    def handle(self, *args, **options):
        groups = Group.objects.all()
        if not groups.exists():
            self.stdout.write(self.style.ERROR('Группы не найдены'))
            return

        self.stdout.write(self.style.WARNING(f'Найдено групп: {groups.count()}'))

        created_count = 0
        skipped_count = 0

        for group in groups:
            num_days = random.randint(2, 4)
            selected_days = random.sample(self.DAYS, num_days)
            selected_days.sort(key=lambda d: self.DAYS.index(d))

            for day in selected_days:
                start_time, end_time = random.choice(self.TIME_SLOTS)

                existing = Schedule.objects.filter(
                    group=group,
                    day_of_week=day,
                    is_active=True,
                ).exists()

                if existing:
                    skipped_count += 1
                    continue

                Schedule.objects.create(
                    group=group,
                    day_of_week=day,
                    start_time=parse_time(start_time),
                    end_time=parse_time(end_time),
                    is_active=True,
                )
                created_count += 1
                self.stdout.write(
                    f'  {group.name} — {day} {start_time}-{end_time}'
                )

        self.stdout.write(self.style.SUCCESS(
            f'\nИтого: создано {created_count}, пропущено {skipped_count}'
        ))
