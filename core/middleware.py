"""
Middleware для автоматического логирования всех запросов к API.
"""
import json
from django.utils import timezone
from audit.models import ActionLog
from accounts.models import User


class RequestLoggingMiddleware:
    """
    Middleware для логирования всех API запросов.
    Должен быть добавлен в MIDDLEWARE в settings.py после AuthenticationMiddleware.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        
        # Пути которые не нужно логировать
        self.excluded_paths = [
            '/api/docs/',
            '/api/schema/',
            '/admin/',
            '/static/',
            '/media/',
        ]
        
        # Методы которые не нужно логировать (можно настроить)
        self.excluded_methods = ['OPTIONS', 'HEAD']
    
    def __call__(self, request):
        # Пропускаем исключённые пути
        if any(request.path.startswith(path) for path in self.excluded_paths):
            return self.get_response(request)
        
        # Пропускаем исключённые методы
        if request.method in self.excluded_methods:
            return self.get_response(request)
        
        # Получаем ответ
        response = self.get_response(request)
        
        # Логируем только API запросы
        if request.path.startswith('/api/'):
            self._log_request(request, response)
        
        return response
    
    def _log_request(self, request, response):
        """Логирование запроса в ActionLog"""
        try:
            # Получаем пользователя если аутентифицирован
            user = getattr(request, 'user', None)
            if not user or not user.is_authenticated:
                user = None
            
            # Определяем тип действия на основе метода и пути
            action = self._determine_action(request)
            
            # Извлекаем entity_type и entity_id из пути
            entity_type, entity_id = self._extract_entity_info(request)
            
            # Собираем payload
            payload = {
                'method': request.method,
                'path': request.path,
                'status_code': response.status_code,
                'query_params': dict(request.GET) if request.GET else None,
            }
            
            # Добавляем тело запроса если есть (для POST/PUT/PATCH)
            if request.method in ['POST', 'PUT', 'PATCH'] and hasattr(request, 'data'):
                try:
                    # Ограничиваем размер тела
                    body_str = json.dumps(request.data) if request.data else None
                    if body_str and len(body_str) < 10000:  # макс 10KB
                        payload['request_body'] = request.data
                except:
                    pass
            
            # Получаем IP адрес
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0]
            else:
                ip = request.META.get('REMOTE_ADDR')
            
            # Создаём запись лога
            ActionLog.objects.create(
                user=user,
                action=action,
                entity_type=entity_type or 'API',
                entity_id=entity_id or '00000000-0000-0000-0000-000000000000',
                payload=payload,
                ip_address=ip,
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
            )
        except Exception as e:
            # Игнорируем ошибки логирования чтобы не ломать основной запрос
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f'Error logging request: {e}')
    
    def _determine_action(self, request):
        """Определение типа действия на основе метода и пути"""
        method = request.method
        path = request.path.lower()
        
        if 'student' in path:
            if method == 'POST':
                return ActionLog.Action.STUDENT_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.STUDENT_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.STUDENT_DELETED
        elif 'mentor' in path and 'attendance' not in path:
            if method == 'POST':
                return ActionLog.Action.MENTOR_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.MENTOR_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.MENTOR_DELETED
        elif 'enrollment' in path or 'group' in path:
            if method == 'POST':
                return ActionLog.Action.ENROLLMENT_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.ENROLLMENT_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.ENROLLMENT_DELETED
        elif 'invoice' in path:
            if method == 'POST':
                return ActionLog.Action.INVOICE_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.INVOICE_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.INVOICE_DELETED
        elif 'payment' in path:
            if method == 'POST':
                return ActionLog.Action.PAYMENT_ACCEPTED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.PAYMENT_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.PAYMENT_DELETED
        elif 'attendance' in path:
            if method == 'POST':
                return ActionLog.Action.ATTENDANCE_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.ATTENDANCE_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.ATTENDANCE_DELETED
        elif 'course' in path:
            if method == 'POST':
                return ActionLog.Action.COURSE_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.COURSE_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.COURSE_DELETED
        elif 'room' in path:
            if method == 'POST':
                return ActionLog.Action.ROOM_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.ROOM_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.ROOM_DELETED
        elif 'schedule' in path:
            if method == 'POST':
                return ActionLog.Action.SCHEDULE_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.SCHEDULE_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.SCHEDULE_DELETED
        elif 'expense' in path:
            if method == 'POST':
                return ActionLog.Action.EXPENSE_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.EXPENSE_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.EXPENSE_DELETED
        elif 'income' in path:
            if method == 'POST':
                return ActionLog.Action.INCOME_CREATED
            elif method in ['PUT', 'PATCH']:
                return ActionLog.Action.INCOME_UPDATED
            elif method == 'DELETE':
                return ActionLog.Action.INCOME_DELETED
        
        # По умолчанию
        return ActionLog.Action.API_REQUEST
    
    def _extract_entity_info(self, request):
        """
        Извлечение типа сущности и ID из пути.
        Пример: /api/students/123/ -> ('Student', '123')
        """
        path_parts = request.path.strip('/').split('/')
        
        # Ищем UUID в пути (обычно это последний или предпоследний элемент)
        entity_id = None
        entity_type = None
        
        import re
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        
        for i, part in enumerate(path_parts):
            if uuid_pattern.match(part):
                entity_id = part
                # Пытаемся определить тип сущности из предыдущего элемента
                if i > 0:
                    entity_type = self._map_path_to_entity_type(path_parts[i-1])
                break
        
        return entity_type, entity_id or '00000000-0000-0000-0000-000000000000'
    
    def _map_path_to_entity_type(self, path_part):
        """Маппинг части пути к типу сущности"""
        mapping = {
            'students': 'Student',
            'mentors': 'Mentor',
            'groups': 'Group',
            'enrollments': 'Enrollment',
            'invoices': 'Invoice',
            'payments': 'Payment',
            'attendance': 'Attendance',
            'courses': 'Course',
            'rooms': 'Room',
            'schedules': 'Schedule',
            'expenses': 'Expense',
            'incomes': 'Income',
        }
        return mapping.get(path_part.lower(), 'API')
