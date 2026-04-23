from django.db import models


class Configuration(models.Model):
    class GradingSystem(models.TextChoices):
        FIVE_POINT    = 'five_point',    '5-балльная'
        HUNDRED_POINT = 'hundred_point', '100-балльная'
        NO_GRADES     = 'no_grades',     'Без оценок'

    grading_system = models.CharField(
        max_length=20,
        choices=GradingSystem.choices,
        default=GradingSystem.NO_GRADES,
    )
    school_mode = models.BooleanField(
        default=False,
        help_text='Режим школы: ментор→учитель, студент→ученик, курс→предмет'
    )
    attendance_edit_hours = models.PositiveSmallIntegerField(
        default=24,
        help_text='Часы для редактирования посещаемости после занятия'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Конфигурация'
        verbose_name_plural = 'Конфигурация'

    def __str__(self):
        return f"Config: {self.get_grading_system_display()}, school_mode={self.school_mode}"

    @classmethod
    def get_config(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj
