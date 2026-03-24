import uuid
from django.db import models
from accounts.models import User

class ActionLogManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset()

class ActionLog(models.Model):
    class Action(models.TextChoices):
        ENROLLMENT_CREATED  = 'enrollment_created',  'Зачисление'
        STATUS_CHANGED      = 'status_changed',      'Смена статуса'
        INVOICE_CREATED     = 'invoice_created',     'Создание счёта'
        INVOICE_CANCELLED   = 'invoice_cancelled',   'Аннулирование счёта'
        PAYMENT_ACCEPTED    = 'payment_accepted',    'Приём платежа'
        PAYMENT_CANCELLED   = 'payment_cancelled',   'Аннулирование платежа'
        PRICE_CHANGED       = 'price_changed',       'Изменение тарифа'
        FREEZE_SET          = 'freeze_set',          'Заморозка'
        TRANSFER            = 'transfer',            'Перевод в группу'

    objects = ActionLogManager()

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user        = models.ForeignKey(User, on_delete=models.PROTECT,
                                    related_name='action_logs')
    action      = models.CharField(max_length=30, choices=Action.choices)
    entity_type = models.CharField(max_length=50)   # 'Student', 'Invoice', ...
    entity_id   = models.UUIDField()
    payload     = models.JSONField(default=dict)    # {"old": ..., "new": ...}
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        # Запрет удаления и изменения через DB-уровень реализуется
        # через кастомный менеджер / permissions

    def __str__(self):
        return f"{self.user} | {self.action} | {self.entity_type}:{self.entity_id}"
    
    def delete(self, *args, **kwargs):
        raise PermissionError("ActionLog cannot be deleted")

    def save(self, *args, **kwargs):
        if self.pk and ActionLog.objects.filter(pk=self.pk).exists():
            # попытка обновить существующую запись
            raise PermissionError("ActionLog cannot be modified")
        super().save(*args, **kwargs)