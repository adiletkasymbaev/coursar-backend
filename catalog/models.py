import uuid
from django.db import models

class Course(models.Model):
    class Category(models.TextChoices):
        IT       = 'it',       'IT'
        KIDS     = 'kids', 'Детский IT'
        LANGUAGE = 'language', 'Языковой'
        OTHER    = 'other',    'Другое'

    id              = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name            = models.CharField(max_length=200)
    category        = models.CharField(max_length=20, choices=Category.choices)
    default_price   = models.PositiveIntegerField()        # сомы
    duration_months = models.PositiveSmallIntegerField(null=True, blank=True)
    is_active       = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Room(models.Model):
    id        = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name      = models.CharField(max_length=100)
    capacity  = models.PositiveSmallIntegerField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name