from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models

class CustomUserManager(UserManager):
    """Кастомный менеджер для User с поддержкой role"""
    
    def _create_user(self, username, email, password, **extra_fields):
        return super()._create_user(username, email, password, **extra_fields)
    
    def create_user(self, username, email=None, password=None, **extra_fields):
        return super().create_user(username, email, password, **extra_fields)
    
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', 'director')
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER    = 'manager',    'Менеджер'
        MENTOR     = 'mentor',     'Ментор'
        STUDENT    = 'student',    'Ученик'
        DIRECTOR   = 'director',   'Руководитель'
        ADMIN      = 'admin',      'Администратор'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MANAGER)
    groups = models.ManyToManyField(
        'auth.Group',
        blank=True,
        related_name='accounts_user_set',
        verbose_name='groups',
        help_text='The groups this user belongs to.'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        blank=True,
        related_name='accounts_user_set',
        verbose_name='permissions',
        help_text='Specific permissions for this user.'
    )
    mentor_profile = models.OneToOneField(
        'people.Mentor',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='django_user'
    )
    student_profile = models.OneToOneField(
        'people.Student',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='django_user'
    )

    objects = CustomUserManager()

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"