import uuid
from django.db import models
from accounts.models import User
from groups.models import Enrollment

class Lesson(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'Запланировано'
        ONGOING   = 'ongoing',   'Идёт'
        COMPLETED = 'completed', 'Завершено'
        CANCELLED = 'cancelled', 'Отменено'

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4)
    group            = models.ForeignKey('groups.Group', on_delete=models.PROTECT, related_name='lessons')
    mentor           = models.ForeignKey('people.Mentor', on_delete=models.PROTECT, related_name='lessons')
    scheduled_at     = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=60)
    status           = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)

    is_rescheduled = models.BooleanField(default=False, help_text="Урок перенесён")
    rescheduled_from_date = models.DateTimeField(null=True, blank=True, help_text="Исходная дата до переноса")
    substitute_mentor = models.ForeignKey('people.Mentor', on_delete=models.SET_NULL, null=True, blank=True, related_name='substitute_lessons', help_text="Ментор-заменитель")
    substitute_mentor_name = models.CharField(max_length=200, blank=True, help_text="Имя заменяющего (если не ментор из системы)")

    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-scheduled_at']

    def __str__(self):
        return f"{self.group.name} | {self.scheduled_at:%Y-%m-%d %H:%M}"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'present',  'Присутствовал'
        ABSENT  = 'absent',   'Отсутствовал'
        LATE    = 'late',     'Опоздал'
        TRIAL   = 'trial',    'Пробный'
        EXCUSED = 'excused',  'Уважительная причина'

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4)
    enrollment = models.ForeignKey(Enrollment, null=True, blank=True,
                                on_delete=models.PROTECT,
                                 related_name='attendances')
    student    = models.ForeignKey('people.Student', on_delete=models.PROTECT,
                                related_name='attendances')
    group      = models.ForeignKey('groups.Group', on_delete=models.PROTECT,
                                related_name='attendances')
    lesson     = models.ForeignKey('Lesson', on_delete=models.PROTECT, null=True, blank=True, related_name='attendances')
    lesson_date = models.DateField()
    status      = models.CharField(max_length=10, choices=Status.choices)
    grade       = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Оценка (опционально)")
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
        student_name = self.student.last_name if self.student else 'Unknown'
        return f"{student_name} | {self.lesson_date} | {self.status}"
    
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.enrollment is None and self.status != self.Status.TRIAL:
            raise ValidationError("enrollment обязателен для не-пробных занятий")


# ==================== MENTOR ATTENDANCE ====================

class MentorAttendance(models.Model):
    """
    Посещения менторов (приход/уход из офиса).
    Каждый день: одна запись = один приход + один уход.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    mentor = models.ForeignKey(
        'people.Mentor', on_delete=models.PROTECT,
        related_name='attendances'
    )
    visit_date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True, help_text="Время прихода")
    check_out = models.DateTimeField(null=True, blank=True, help_text="Время ухода")
    # Устройство, с которого ментор отсканировал QR
    device_fingerprint = models.CharField(max_length=500, blank=True)
    # Модель устройства (например: iPhone 14, Samsung S23)
    device_model = models.CharField(max_length=200, blank=True)
    # Флаг: устройство сканирования отличается от устройства прихода
    is_from_different_device = models.BooleanField(default=False)

    # Отмена и архивация
    is_archived = models.BooleanField(default=False, help_text="Скрыто в архив")
    cancelled_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='cancelled_mentor_attendances',
        help_text="Руководитель, отменивший посещение"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-visit_date', '-check_in']
        constraints = [
            models.UniqueConstraint(
                fields=['mentor', 'visit_date'],
                name='unique_mentor_attendance_per_day'
            ),
        ]

    def __str__(self):
        parts = [f"{self.mentor.full_name}", str(self.visit_date)]
        if self.check_in:
            parts.append(f"in={self.check_in:%H:%M}")
        if self.check_out:
            parts.append(f"out={self.check_out:%H:%M}")
        if self.is_archived:
            parts.append("archived")
        if self.cancelled_by:
            parts.append("cancelled")
        return " | ".join(parts)

    @property
    def work_duration_minutes(self):
        """Длительность работы в минутах"""
        if not self.check_in or not self.check_out:
            return None
        delta = self.check_out - self.check_in
        return int(delta.total_seconds() / 60)

    @property
    def is_cancelled(self):
        """Отменено ли посещение"""
        return self.cancelled_by is not None

    def get_device_model(self):
        """Пытается извлечь модель устройства из user-agent"""
        ua = self.device_fingerprint or ''
        # Это хэш, поэтому модель устройства заполняется отдельно
        return self.device_model or 'Не определено'


class MentorQRToken(models.Model):
    """
    Токены для QR-кодов посещений менторов.
    Токен привязывается к ментору и устройству при сканировании.
    Один токен = 1 использование (приход ИЛИ уход).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    mentor = models.ForeignKey(
        'people.Mentor', on_delete=models.CASCADE,
        related_name='qr_tokens'
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    use_count = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    # Устройство, с которого впервые отсканирован
    device_fingerprint = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(help_text="Срок действия токена")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"QR {self.mentor.full_name} | used={self.use_count > 0}"

    @property
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() > self.expires_at

    @property
    def is_fully_used(self):
        return self.use_count >= 1

    @property
    def is_valid(self):
        return not self.is_fully_used and not self.is_expired