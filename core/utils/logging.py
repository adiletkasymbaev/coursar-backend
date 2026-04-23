"""
Утилиты для логирования действий пользователей.
Используйте эти функции в views и serializers для явного логирования.
"""
from audit.models import ActionLog
from django.utils import timezone


def log_user_action(
    user,
    action,
    entity_type,
    entity_id,
    payload=None,
    request=None,
    old_data=None,
    new_data=None
):
    """
    Логирование действия пользователя.
    
    Args:
        user: Пользователь, совершивший действие
        action: Тип действия (из ActionLog.Action.choices)
        entity_type: Тип сущности (напр. 'Student', 'Invoice')
        entity_id: UUID сущности
        payload: Дополнительные данные (dict)
        request: Django request объект (для извлечения метаданных)
        old_data: Старые данные (для обновлений)
        new_data: Новые данные (для обновлений/созданий)
    """
    if payload is None:
        payload = {}
    
    # Добавляем данные об изменениях если есть
    if old_data is not None:
        payload['old'] = old_data
    if new_data is not None:
        payload['new'] = new_data
    
    # Добавляем метаданные из request если есть
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        
        payload['_request_meta'] = {
            'ip_address': ip,
            'user_agent': request.META.get('HTTP_USER_AGENT', '')[:500],
            'path': request.path,
            'method': request.method,
        }
        
        # Создаём запись лога с IP и user agent
        return ActionLog.objects.create(
            user=user,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload,
            ip_address=ip,
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
    
    return ActionLog.objects.create(
        user=user,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload
    )


def log_create_action(user, entity, request=None, extra_data=None):
    """Логирование создания сущности"""
    entity_type = entity.__class__.__name__
    payload = {
        'entity': str(entity),
        **(extra_data or {})
    }
    
    # Добавляем основные поля сущности
    for field in entity._meta.fields:
        if field.name not in ['id', 'created_at', 'updated_at', 'deleted_at', 'deleted_by']:
            value = getattr(entity, field.name, None)
            if value is not None:
                payload[f'{field.name}'] = str(value) if isinstance(value, (list, dict)) else value
    
    return log_user_action(
        user=user,
        action=getattr(ActionLog.Action, f'{entity_type.upper()}_CREATED', ActionLog.Action.API_REQUEST),
        entity_type=entity_type,
        entity_id=entity.id,
        payload=payload,
        request=request
    )


def log_update_action(user, entity, request=None, old_data=None, new_data=None):
    """Логирование обновления сущности"""
    entity_type = entity.__class__.__name__
    
    return log_user_action(
        user=user,
        action=getattr(ActionLog.Action, f'{entity_type.upper()}_UPDATED', ActionLog.Action.API_REQUEST),
        entity_type=entity_type,
        entity_id=entity.id,
        request=request,
        old_data=old_data,
        new_data=new_data
    )


def log_delete_action(user, entity_type, entity_id, entity_str=None, request=None):
    """Логирование удаления сущности"""
    payload = {
        'entity_str': entity_str,
        'deleted_at': timezone.now().isoformat()
    }
    
    return log_user_action(
        user=user,
        action=getattr(ActionLog.Action, f'{entity_type.upper()}_DELETED', ActionLog.Action.API_REQUEST),
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
        request=request
    )


def log_action_wrapper(action_type):
    """
    Декоратор для автоматического логирования действий в views.
    
    Использование:
        @log_action_wrapper(ActionLog.Action.STUDENT_CREATED)
        def perform_create(self, serializer):
            serializer.save(created_by=self.request.user)
    """
    def decorator(func):
        def wrapper(self, *args, **kwargs):
            # Выполняем оригинальную функцию
            result = func(self, *args, **kwargs)
            
            # Получаем request и user
            request = getattr(self, 'request', None)
            user = request.user if request else None
            
            # Пытаемся определить сущность из result или kwargs
            entity = kwargs.get('instance')
            if entity is None and hasattr(result, 'instance'):
                entity = result.instance
            
            if entity and user:
                entity_type = entity.__class__.__name__
                log_user_action(
                    user=user,
                    action=action_type,
                    entity_type=entity_type,
                    entity_id=entity.id,
                    request=request
                )
            
            return result
        return wrapper
    return decorator
