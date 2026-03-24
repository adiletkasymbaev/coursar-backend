import uuid
from django.db import models
from accounts.models import User
from groups.models import Enrollment

class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'present',  'Присутствовал'
        ABSENT  = 'absent',   'Отсутствовал'
        LATE    = 'late',     'Опоздал'
        TRIAL   = 'trial',    'Пробный'

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4)
    enrollment = models.ForeignKey(Enrollment, null=True, blank=True,
                               on_delete=models.PROTECT,
                                related_name='attendances')
    student    = models.ForeignKey('people.Student', on_delete=models.PROTECT,
                                related_name='attendances')
    group      = models.ForeignKey('groups.Group', on_delete=models.PROTECT,
                                related_name='attendances')
    lesson_date = models.DateField()
    status      = models.CharField(max_length=10, choices=Status.choices)
    note        = models.TextField(blank=True)
    marked_by   = models.ForeignKey(User, on_delete=models.PROTECT)
    marked_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # для зачисленных: один раз в день
            models.UniqueConstraint(
                fields=['enrollment', 'lesson_date'],
                condition=models.Q(enrollment__isnull=False),
                name='unique_attendance_per_enrollment_per_day'
            ),
            # для пробных: один студент — одна группа — один день
            models.UniqueConstraint(
                fields=['student', 'group', 'lesson_date'],
                condition=models.Q(enrollment__isnull=True),
                name='unique_trial_per_student_group_day'
            ),
        ]

    def __str__(self):
        return f"{self.enrollment.student} | {self.lesson_date} | {self.status}"
    
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.enrollment is None and self.status != self.Status.TRIAL:
            raise ValidationError("enrollment обязателен для не-пробных занятий")