import uuid
from django.db import models
from django.utils import timezone


class SoftDeleteManager(models.Manager):
    """Менеджер для моделей с поддержкой мягкого удаления"""
    
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)
    
    def all_with_deleted(self):
        """Получить все записи, включая удалённые"""
        return super().get_queryset()
    
    def only_deleted(self):
        """Получить только удалённые записи"""
        return super().get_queryset().filter(deleted_at__isnull=False)


class SoftDeleteModel(models.Model):
    """
    Базовая модель с поддержкой мягкого удаления.
    Наследуйте все модели от этой для автоматической поддержки soft delete.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_deleted_items'
    )
    
    objects = SoftDeleteManager()
    all_objects = models.Manager()
    
    class Meta:
        abstract = True
    
    def delete(self, using=None, keep_parents=False, request_user=None):
        """
        Мягкое удаление записи.
        Если нужно жёсткое удаление - используйте hard_delete().
        
        Args:
            using: DB alias (не используется)
            keep_parents: Сохранять ли родительские записи (не используется)
            request_user: Пользователь, который удаляет (для логирования)
        """
        self.deleted_at = timezone.now()
        if request_user:
            self.deleted_by = request_user
        self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
    
    def hard_delete(self, *args, **kwargs):
        """Полное удаление записи из БД"""
        super().delete(*args, **kwargs)
    
    def restore(self):
        """Восстановление удалённой записи"""
        self.deleted_at = None
        self.deleted_by = None
        self.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
    
    @property
    def is_deleted(self):
        """Проверка, удалена ли запись"""
        return self.deleted_at is not None


class TimestampedModel(models.Model):
    """Базовая модель с временными метками без soft delete"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True
