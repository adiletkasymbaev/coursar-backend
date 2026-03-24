# Система расписания занятий

## Обзор

Реализована система управления **графиком занятий** для групп. Расписание определяет в какие дни недели и во сколько проходят занятия.

**Важно:** Это не журнал посещаемости с темами и ДЗ, а именно **график** (например, "Пн/Ср/Пт в 18:00").

## Модели данных

### Group

Группа имеет тип и базовое расписание:

```python
class GroupType(models.TextChoices):
    REGULAR    = 'regular', 'Постоянная группа'
    INDIVIDUAL = 'individual', 'Индивидуальная группа'
```

**Поля группы:**
- `group_type` — тип группы
- `schedule` (JSON) — базовое расписание `[{"day": "monday", "time": "18:00"}]`
- `max_students` — максимальное количество студентов

### Schedule (новая модель)

Модель для хранения элементов расписания группы:

```python
class Schedule(models.Model):
    class DayOfWeek(models.TextChoices):
        MONDAY    = 'monday', 'Понедельник'
        TUESDAY   = 'tuesday', 'Вторник'
        WEDNESDAY = 'wednesday', 'Среда'
        THURSDAY  = 'thursday', 'Четверг'
        FRIDAY    = 'friday', 'Пятница'
        SATURDAY  = 'saturday', 'Суббота'
        SUNDAY    = 'sunday', 'Воскресенье'
```

**Поля:**
- `group` — связь с группой
- `day_of_week` — день недели (обязательно)
- `start_time`, `end_time` — время начала и окончания
- `valid_until` — дата окончания действия (опционально, null = бессрочно)
- `room` — комната (опционально, если отличается от основной)
- `note` — комментарий
- `is_active` — активность расписания

**Вычисляемые свойства:**
- `duration_minutes` — длительность в минутах
- `is_valid` — действует ли ещё это расписание (проверяет valid_until)

## API Endpoints

### Список расписаний
```
GET /api/groups/schedules/
```

**Параметры фильтрации:**
- `group` (UUID) — ID группы
- `day_of_week` (str) — день недели (monday/tuesday/...)
- `is_active` (bool) — активные расписания
- `ordering` — сортировка (`day_of_week`, `start_time`)

### Создание элемента расписания
```
POST /api/groups/schedules/create/
```

**Тело запроса:**
```json
{
    "group_id": "uuid-группы",
    "day_of_week": "monday",           // Один день
    "days_of_week": ["monday", "wednesday", "friday"],  // Или несколько дней
    "start_time": "18:00",
    "end_time": "20:00",
    "valid_until": "2024-12-31",  // опционально
    "room_id": "uuid-комнаты",     // опционально
    "note": "Основная группа"
}
```

**Примеры:**

1. **Один день:**
```json
{
    "group_id": "uuid",
    "day_of_week": "monday",
    "start_time": "18:00",
    "end_time": "20:00",
    "note": "Понедельник"
}
```

2. **Несколько дней (создаётся 3 записи):**
```json
{
    "group_id": "uuid",
    "days_of_week": ["monday", "wednesday", "friday"],
    "start_time": "18:00",
    "end_time": "20:00",
    "note": "Основное расписание"
}
```

### Детальная информация о расписании
```
GET /api/groups/schedules/{id}/
```

**Ответ:**
```json
{
    "id": "uuid",
    "group": {
        "id": "uuid",
        "name": "Python Group 1",
        "course_name": "Python Developer"
    },
    "day_of_week": "monday",
    "day_of_week_display": "Понедельник",
    "start_time": "18:00",
    "end_time": "20:00",
    "duration_minutes": 120,
    "valid_until": null,
    "is_valid": true,
    "room": null,
    "note": "Основная группа",
    "is_active": true,
    "created_at": "2024-03-25T10:00:00Z",
    "updated_at": "2024-03-25T10:00:00Z"
}
```

### Обновление расписания
```
PATCH /api/groups/schedules/{id}/update/
```

**Можно обновить:**
- `day_of_week`, `start_time`, `end_time`
- `valid_until`, `note`, `is_active`

### Расписание конкретной группы
```
GET /api/groups/groups/{group_id}/schedules/
```

**Параметры:**
- `is_active` (bool) — только активные расписания

**Ответ:**
```json
[
    {
        "id": "uuid-1",
        "day_of_week": "monday",
        "day_of_week_display": "Понедельник",
        "start_time": "18:00",
        "end_time": "20:00",
        "duration_minutes": 120,
        "is_valid": true,
        "note": "Основное занятие"
    },
    {
        "id": "uuid-2",
        "day_of_week": "wednesday",
        "day_of_week_display": "Среда",
        "start_time": "18:00",
        "end_time": "20:00",
        "duration_minutes": 120,
        "is_valid": true,
        "note": ""
    }
]
```

## Сценарии использования

### 1. Создание расписания для постоянной группы

```python
# Создаём группу
group = Group.objects.create(
    course=course,
    mentor=mentor,
    room=room,
    name='Python Regular',
    group_type=Group.GroupType.REGULAR,
    max_students=12,
    schedule=[
        {'day': 'monday', 'time': '18:00'},
        {'day': 'wednesday', 'time': '18:00'}
    ],
    started_at=date.today()
)

# Добавляем элементы расписания
Schedule.objects.create(
    group=group,
    day_of_week=Schedule.DayOfWeek.MONDAY,
    start_time=time(18, 0),
    end_time=time(20, 0),
    note='Основное занятие'
)

Schedule.objects.create(
    group=group,
    day_of_week=Schedule.DayOfWeek.WEDNESDAY,
    start_time=time(18, 0),
    end_time=time(20, 0),
    note='Основное занятие'
)
```

### 2. Создание временного расписания

```python
# Временная группа на период практики
Schedule.objects.create(
    group=group,
    day_of_week=Schedule.DayOfWeek.SATURDAY,
    start_time=time(14, 0),
    end_time=time(16, 0),
    valid_until=date(2024, 6, 30),  # Действует до конца июня
    note='Практические занятия'
)
```

### 3. Изменение расписания

```python
# Меняем время занятия
schedule = Schedule.objects.get(id='uuid')
schedule.start_time = time(19, 0)
schedule.end_time = time(21, 0)
schedule.save()

# Отключаем расписание (не удаляем)
schedule.is_active = False
schedule.save()
```

### 4. Проверка актуальности расписания

```python
# Проверяем действует ли ещё расписание
if schedule.is_valid:
    print("Расписание действует")
else:
    print("Расписание устарело")

# Получаем все действующие расписания группы
active_schedules = group.schedules.filter(
    is_active=True,
    valid_until__gte=date.today()
)
```

## Типы групп

### Постоянная группа (`regular`)

- Фиксированное расписание по дням недели
- `max_students` > 1
- Элементы Schedule создаются один раз и действуют бессрочно

**Пример:**
```json
{
    "name": "Python Group 1",
    "group_type": "regular",
    "max_students": 12,
    "schedule": [
        {"day": "monday", "time": "18:00"},
        {"day": "wednesday", "time": "18:00"}
    ]
}
```

### Индивидуальная группа (`individual`)

- Гибкое расписание
- `max_students` = 1
- Расписание может часто меняться

**Пример:**
```json
{
    "name": "Individual Python",
    "group_type": "individual",
    "max_students": 1,
    "schedule": []
}
```

## Тесты

Все функции покрыты тестами:

```bash
# Тесты для расписания
pytest groups/tests.py::TestScheduleListView -v
pytest groups/tests.py::TestScheduleCreateView -v
pytest groups/tests.py::TestScheduleDetailView -v
pytest groups/tests.py::TestScheduleUpdateView -v
pytest groups/tests.py::TestGroupScheduleView -v
pytest groups/tests.py::TestGroupType -v
```

**Итого: 17 тестов — все проходят!**

## Swagger документация

Документация доступна по адресу:
```
GET /api/schema/swagger/
```

Новые endpoint'ы помечены тегом `schedule`.

## Миграции

Примените миграцию:
```bash
python manage.py migrate
```

## Примеры использования на фронтенде

### Получение расписания группы
```javascript
const schedule = await api.get(`/groups/groups/${groupId}/schedules/`, {
    params: { is_active: true }
});

// Отображение
schedule.forEach(slot => {
    console.log(`${slot.day_of_week_display}: ${slot.start_time} - ${slot.end_time}`);
});
```

### Создание расписания
```javascript
await api.post('/groups/schedules/create/', {
    group_id: groupId,
    day_of_week: 'monday',
    start_time: '18:00',
    end_time: '20:00',
    note: 'Основное занятие'
});
```

### Временное расписание
```javascript
await api.post('/groups/schedules/create/', {
    group_id: groupId,
    day_of_week: 'saturday',
    start_time: '14:00',
    end_time: '16:00',
    valid_until: '2024-06-30',
    note: 'Дополнительные занятия'
});
```

### Проверка актуальности
```javascript
const schedule = await api.get(`/groups/schedules/${scheduleId}/`);

if (!schedule.is_valid) {
    console.warn('Расписание устарело!');
}
```

## Отличия от старой версии

| Было (неправильно) | Стало (правильно) |
|-------------------|-------------------|
| `lesson_date` — дата каждого занятия | Нет дат, только дни недели |
| `topic`, `homework` — тема и ДЗ | Только `note` — комментарий |
| `is_completed`, `is_cancelled` | `is_active`, `is_valid` |
| Учёт посещаемости | Только график занятий |
| `schedule_type` (regular/individual) | `day_of_week` (понедельник/вторник/...) |
| Замещающие занятия | Нет, только базовое расписание |
