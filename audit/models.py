import uuid
from django.db import models
from accounts.models import User


class ActionLogManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset()
    
    def log_action(self, user, action, entity_type, entity_id, payload=None, request=None):
        """
        Создать запись лога действия.
        
        Args:
            user: Пользователь, совершивший действие
            action: Тип действия (из Action.choices)
            entity_type: Тип сущности (напр. 'Student', 'Invoice')
            entity_id: UUID сущности
            payload: Дополнительные данные (dict)
            request: Django request объект (для извлечения метаданных)
        """
        if payload is None:
            payload = {}
        
        # Добавляем метаданные из request если есть
        if request:
            payload['_request_meta'] = {
                'ip_address': self._get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', '')[:500],
            }
        
        return self.create(
            user=user,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload
        )
    
    @staticmethod
    def _get_client_ip(request):
        """Получение IP адреса клиента из request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class ActionLog(models.Model):
    class Action(models.TextChoices):
        # === ENROLLMENT ACTIONS ===
        ENROLLMENT_CREATED  = 'enrollment_created',  'Зачисление'
        ENROLLMENT_UPDATED  = 'enrollment_updated',  'Обновление зачисления'
        ENROLLMENT_DELETED  = 'enrollment_deleted',  'Удаление зачисления'
        STATUS_CHANGED      = 'status_changed',      'Смена статуса'
        FREEZE_SET          = 'freeze_set',          'Заморозка'
        TRANSFER            = 'transfer',            'Перевод в группу'
        PRICE_CHANGED       = 'price_changed',       'Изменение тарифа'
        
        # === INVOICE ACTIONS ===
        INVOICE_CREATED     = 'invoice_created',     'Создание счёта'
        INVOICE_UPDATED     = 'invoice_updated',     'Обновление счёта'
        INVOICE_DELETED     = 'invoice_deleted',     'Удаление счёта'
        INVOICE_CANCELLED   = 'invoice_cancelled',   'Аннулирование счёта'
        
        # === PAYMENT ACTIONS ===
        PAYMENT_ACCEPTED    = 'payment_accepted',    'Приём платежа'
        PAYMENT_UPDATED     = 'payment_updated',     'Обновление платежа'
        PAYMENT_DELETED     = 'payment_deleted',     'Удаление платежа'
        PAYMENT_CANCELLED   = 'payment_cancelled',   'Аннулирование платежа'
        PAYMENT_CANCEL_REQUESTED = 'payment_cancel_requested', 'Запрос на аннулирование'
        
        # === STUDENT ACTIONS ===
        STUDENT_CREATED     = 'student_created',     'Создание студента'
        STUDENT_UPDATED     = 'student_updated',     'Обновление студента'
        STUDENT_DELETED     = 'student_deleted',     'Удаление студента'
        
        # === MENTOR ACTIONS ===
        MENTOR_CREATED      = 'mentor_created',      'Создание ментора'
        MENTOR_UPDATED      = 'mentor_updated',      'Обновление ментора'
        MENTOR_DELETED      = 'mentor_deleted',      'Удаление ментора'
        
        # === GROUP ACTIONS ===
        GROUP_CREATED       = 'group_created',       'Создание группы'
        GROUP_UPDATED       = 'group_updated',       'Обновление группы'
        GROUP_DELETED       = 'group_deleted',       'Удаление группы'
        
        # === COURSE ACTIONS ===
        COURSE_CREATED      = 'course_created',      'Создание курса'
        COURSE_UPDATED      = 'course_updated',      'Обновление курса'
        COURSE_DELETED      = 'course_deleted',      'Удаление курса'
        
        # === ROOM ACTIONS ===
        ROOM_CREATED        = 'room_created',        'Создание аудитории'
        ROOM_UPDATED        = 'room_updated',        'Обновление аудитории'
        ROOM_DELETED        = 'room_deleted',        'Удаление аудитории'
        
        # === ATTENDANCE ACTIONS ===
        ATTENDANCE_CREATED  = 'attendance_created',  'Запись посещаемости'
        ATTENDANCE_UPDATED  = 'attendance_updated',  'Обновление посещаемости'
        ATTENDANCE_DELETED  = 'attendance_deleted',  'Удаление посещаемости'
        
        # === MENTOR ATTENDANCE ACTIONS ===
        MENTOR_CHECK_IN     = 'mentor_check_in',     'Приход ментора'
        MENTOR_CHECK_OUT    = 'mentor_check_out',    'Уход ментора'
        MENTOR_ATTENDANCE_CANCELLED = 'mentor_attendance_cancelled', 'Отмена посещения'
        MENTOR_ATTENDANCE_ARCHIVED  = 'mentor_attendance_archived',  'Архивация посещения'
        
        # === SCHEDULE ACTIONS ===
        SCHEDULE_CREATED    = 'schedule_created',    'Создание расписания'
        SCHEDULE_UPDATED    = 'schedule_updated',    'Обновление расписания'
        SCHEDULE_DELETED    = 'schedule_deleted',    'Удаление расписания'
        
        # === FINANCE ACTIONS ===
        EXPENSE_CREATED     = 'expense_created',     'Создание расхода'
        EXPENSE_UPDATED     = 'expense_updated',     'Обновление расхода'
        EXPENSE_DELETED     = 'expense_deleted',     'Удаление расхода'
        INCOME_CREATED      = 'income_created',      'Создание дохода'
        INCOME_UPDATED      = 'income_updated',      'Обновление дохода'
        INCOME_DELETED      = 'income_deleted',      'Удаление дохода'
        
        # === USER/AUTH ACTIONS ===
        USER_LOGIN          = 'user_login',          'Вход пользователя'
        USER_LOGOUT         = 'user_logout',         'Выход пользователя'
        USER_CREATED        = 'user_created',        'Создание пользователя'
        USER_UPDATED        = 'user_updated',        'Обновление пользователя'
        USER_DELETED        = 'user_deleted',        'Удаление пользователя'
        
        # === API REQUEST LOGGING ===
        API_REQUEST         = 'api_request',         'API запрос'

    objects = ActionLogManager()

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user        = models.ForeignKey(User, on_delete=models.PROTECT,
                                    related_name='action_logs',
                                    null=True, blank=True)
    action      = models.CharField(max_length=50, choices=Action.choices)
    entity_type = models.CharField(max_length=50)   # 'Student', 'Invoice', ...
    entity_id   = models.UUIDField()
    payload     = models.JSONField(default=dict)    # {"old": ..., "new": ...}
    created_at  = models.DateTimeField(auto_now_add=True)
    ip_address  = models.GenericIPAddressField(null=True, blank=True)
    user_agent  = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['entity_type', 'entity_id']),
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['action']),
        ]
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