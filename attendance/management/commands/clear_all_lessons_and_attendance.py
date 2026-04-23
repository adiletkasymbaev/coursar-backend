from django.core.management.base import BaseCommand
from attendance.models import Attendance, Lesson


class Command(BaseCommand):
    help = 'Удаляет все уроки и записи посещаемости'

    def handle(self, *args, **options):
        attendance_count = Attendance.objects.count()
        lesson_count = Lesson.objects.count()

        Attendance.objects.all().delete()
        Lesson.objects.all().delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'Удалено {attendance_count} записей посещаемости и {lesson_count} уроков'
            )
        )
