# IT Run Academy CRM — Полная документация проекта

## Содержание

1. [Обзор проекта](#1-обзор-проекта)
2. [Технологический стек](#2-технологический-стек)
3. [Архитектура приложения](#3-архитектура-приложения)
4. [Система аутентификации](#4-система-аутентификации)
5. [Модели данных](#5-модели-данных)
6. [API Reference](#6-api-reference)
7. [Финансовая система](#7-финансовая-система)
8. [Система аудита](#8-система-аудита)
9. [Бизнес-процессы](#9-бизнес-процессы)
10. [Развёртывание и настройка](#10-развёртывание-и-настройка)

---

## 1. Обзор проекта

**IT Run Academy CRM** — это полноценная система управления образовательным центром для автоматизации бизнес-процессов курсов программирования.

### 1.1 Назначение системы

- Управление студентами и их данными
- Формирование учебных групп и расписания
- Отслеживание посещаемости занятий
- Финансовый учёт (счета, платежи, расходы)
- Контроль задолженностей и просрочек
- Логирование всех действий пользователей
- Статистика и аналитика

### 1.2 Основные возможности

| Функциональная область | Возможности |
|------------------------|-------------|
| **Студенты** | Регистрация, хранение контактных данных, отслеживание источников привлечения, привязка к группам |
| **Группы** | Создание учебных групп, управление расписанием, зачисление/отчисление студентов |
| **Посещаемость** | Отметка присутствия, опозданий, отсутствий, пробных занятий |
| **Финансы** | Выставление счетов, приём платежей, учёт расходов, расчёт просрочек |
| **Справочники** | Курсы, аудитории, менторы |
| **Аудит** | Полное логирование всех значимых действий в системе |
| **Отчётность** | Статистика по студентам, группам, менторам, финансам |

### 1.3 Ролевая модель

| Роль | Описание | Права доступа |
|------|----------|---------------|
| **Director (Руководитель)** | Полный доступ ко всем функциям системы | Все операции + подтверждение аннулирования платежей + просмотр audit логов |
| **Admin (Администратор)** | Администрирование системы | Все операции + подтверждение аннулирования платежей + просмотр audit логов |
| **Manager (Менеджер)** | Операционная работа | Работа со студентами, группами, финансами, посещаемостью |
| **Mentor (Ментор)** | Преподавательская деятельность | Просмотр групп, отметка посещаемости |

---

## 2. Технологический стек

### 2.1 Backend

| Технология | Версия | Назначение |
|------------|--------|------------|
| **Python** | 3.x | Язык программирования |
| **Django** | 6.0.3 | Веб-фреймворк |
| **Django REST Framework** | 3.16.1 | REST API |
| **Simple JWT** | 5.5.1 | JWT аутентификация |
| **Django CORS Headers** | 4.9.0 | CORS middleware |
| **Django Filters** | 25.2 | Фильтрация API |
| **DRF Spectacular** | 0.29.0 | OpenAPI/Swagger документация |

### 2.2 База данных

| Технология | Версия | Назначение |
|------------|--------|------------|
| **PostgreSQL** | (рекомендуется) | Production база данных |
| **SQLite** | (по умолчанию) | Разработка и тестирование |
| **psycopg2-binary** | 2.9.11 | PostgreSQL драйвер |

### 2.3 Тестирование и утилиты

| Пакет | Версия | Назначение |
|-------|--------|------------|
| **pytest** | 9.0.2 | Фреймворк тестирования |
| **pytest-django** | 4.12.0 | Django интеграция для pytest |
| **Pillow** | 12.1.1 | Обработка изображений |
| **python-decouple** | 3.8 | Управление настройками (.env) |
| **PyYAML** | 6.0.3 | YAML парсер |

### 2.4 Frontend (внешняя система)

- CORS настроен для взаимодействия с фронтендом
- JWT токены для авторизации
- Swagger UI для документации API

---

## 3. Архитектура приложения

### 3.1 Структура проекта

```
itruncoursar-backend/
├── config/                 # Конфигурация Django
│   ├── settings.py         # Настройки проекта
│   ├── urls.py             # Корневой URLconf
│   ├── wsgi.py             # WSGI конфигурация
│   └── asgi.py             # ASGI конфигурация
│
├── accounts/               # Приложение аутентификации
│   ├── models.py           # Кастомная модель User
│   ├── serializers.py      # Сериализаторы пользователя
│   ├── views.py            # Views для аутентификации
│   ├── urls.py             # URL маршруты
│   ├── admin.py            # Django admin конфигурация
│   └── tests.py            # Тесты
│
├── people/                 # Студенты и менторы
│   ├── models.py           # модели Student, Mentor
│   ├── serializers.py      # Сериализаторы
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL маршруты
│   ├── admin.py            # Admin конфигурация
│   └── tests.py            # Тесты
│
├── catalog/                # Справочники
│   ├── models.py           # модели Course, Room
│   ├── serializers.py      # Сериализаторы
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL маршруты
│   ├── admin.py            # Admin конфигурация
│   └── tests.py            # Тесты
│
├── groups/                 # Группы и зачисления
│   ├── models.py           # модели Group, Enrollment, Schedule
│   ├── serializers.py      # Сериализаторы
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL маршруты
│   ├── admin.py            # Admin конфигурация
│   └── tests.py            # Тесты
│
├── attendance/             # Посещаемость
│   ├── models.py           # модель Attendance
│   ├── serializers.py      # Сериализаторы
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL маршруты
│   ├── admin.py            # Admin конфигурация
│   └── tests.py            # Тесты
│
├── finance/                # Финансы
│   ├── models.py           # модели Invoice, Payment, Expense
│   ├── serializers.py      # Сериализаторы
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL маршруты
│   ├── admin.py            # Admin конфигурация
│   └── tests.py            # Тесты
│
├── audit/                  # Аудит и логирование
│   ├── models.py           # модель ActionLog
│   ├── serializers.py      # Сериализаторы
│   ├── views.py            # API endpoints
│   ├── urls.py             # URL маршруты
│   ├── signals.py          # Сигналы для логирования
│   ├── admin.py            # Admin конфигурация
│   └── tests.py            # Тесты
│
├── docs/                   # Документация
│   ├── PROJECT_DOCUMENTATION.md  # Этот файл
│   ├── CRM_Specification.docx    # Спецификация CRM
│   └── FINANCIAL_TRACKING.md     # Финансовая документация
│
├── templates/              # Django шаблоны
├── manage.py               # Django management script
├── requirements.txt        # Зависимости Python
├── pytest.ini              # Конфигурация pytest
└── .gitignore              # Git ignore правила
```

### 3.2 URL структура

```
Base URL: http://localhost:8000/

/admin/                     — Django админ-панель
/api/                       — API base path

/api/auth/
    login/                  — POST: Вход в систему
    token/refresh/          — POST: Обновление JWT токена
    logout/                 — POST: Выход из системы
    profile/                — GET: Профиль пользователя
    profile/change-name/    — PUT: Изменение имени
    profile/change-password/— PUT: Изменение пароля
    account/delete/         — DELETE: Удаление аккаунта

/api/people/
    students/               — GET: Список студентов
    students/create/        — POST: Создание студента
    students/<uuid:id>/     — GET: Детальная информация
    students/<uuid:id>/update/ — PUT: Обновление
    students/<uuid:id>/delete/ — DELETE: Удаление
    students/<uuid:id>/financial-stats/ — GET: Финансовая статистика
    
    mentors/                — GET: Список менторов
    mentors/create/         — POST: Создание ментора
    mentors/<uuid:id>/      — GET: Детальная информация
    mentors/<uuid:id>/update/ — PUT: Обновление
    mentors/<uuid:id>/delete/ — DELETE: Удаление

/api/catalog/
    courses/                — GET: Список курсов
    courses/create/         — POST: Создание курса
    courses/<uuid:id>/      — GET: Детальная информация
    courses/<uuid:id>/update/ — PUT: Обновление
    courses/<uuid:id>/delete/ — DELETE: Удаление
    
    rooms/                  — GET: Список аудиторий
    rooms/create/           — POST: Создание аудитории
    rooms/<uuid:id>/        — GET: Детальная информация
    rooms/<uuid:id>/update/ — PUT: Обновление
    rooms/<uuid:id>/delete/ — DELETE: Удаление

/api/groups/
    groups/                 — GET: Список групп
    groups/create/          — POST: Создание группы
    groups/<uuid:id>/       — GET: Детальная информация
    groups/<uuid:id>/update/ — PUT: Обновление
    groups/<uuid:id>/delete/ — DELETE: Удаление
    groups/<uuid:group_id>/schedules/ — GET: Расписание группы
    
    enrollments/            — GET: Список зачислений
    enrollments/create/     — POST: Зачисление студента
    enrollments/<uuid:id>/  — GET: Детальная информация
    enrollments/<uuid:id>/update/ — PUT: Обновление
    enrollments/<uuid:id>/exit/   — POST: Отчисление
    enrollments/<uuid:id>/freeze/ — POST: Заморозка
    enrollments/<uuid:id>/transfer/ — POST: Перевод в группу
    enrollments/<uuid:id>/financial-stats/ — GET: Фин. статистика
    
    schedules/              — GET: Список расписаний
    schedules/create/       — POST: Создание элемента расписания
    schedules/<uuid:id>/    — GET: Детальная информация
    schedules/<uuid:id>/update/ — PUT: Обновление
    
    dashboards/
        general/            — GET: Общая статистика
        students/           — GET: Статистика студентов
        groups/             — GET: Статистика групп
        mentors/            — GET: Статистика менторов

/api/attendance/
    /                       — GET: Список записей
    /                       — POST: Создание записи
    /bulk/                  — POST: Массовое создание
    /stats/                 — GET: Статистика посещаемости
    <uuid:id>/              — GET: Детальная информация
    <uuid:id>/update/       — PUT: Обновление
    <uuid:id>/delete/       — DELETE: Удаление

/api/finance/
    invoices/               — GET: Список счетов
    invoices/create/        — POST: Создание счёта
    invoices/<uuid:id>/     — GET: Детальная информация
    invoices/<uuid:id>/update/ — PUT: Обновление
    invoices/<uuid:id>/delete/ — DELETE: Удаление
    invoices/<uuid:id>/cancel/ — POST: Отмена счёта
    
    payments/               — GET: Список платежей
    payments/create/        — POST: Создание платежа
    payments/<uuid:id>/     — GET: Детальная информация
    payments/<uuid:id>/request-cancel/ — POST: Запрос отмены
    payments/<uuid:id>/confirm-cancel/ — POST: Подтверждение отмены
    
    expenses/               — GET: Список расходов
    expenses/create/        — POST: Создание расхода
    expenses/<uuid:id>/     — GET: Детальная информация
    expenses/<uuid:id>/delete/ — DELETE: Удаление
    
    stats/                  — GET: Финансовая статистика за период

/api/audit/
    logs/                   — GET: Список логов (Director/Admin only)
    logs/<uuid:id>/         — GET: Детальный лог (Director/Admin only)

/api/schema/                — OpenAPI схема
/api/docs/                  — Swagger UI интерфейс
```

### 3.3 База данных

Все модели используют **UUID** в качестве первичного ключа (`UUIDField`), что обеспечивает:
- Уникальность ID across всех сущностей
- Безопасность (непредсказуемые ID)
- Удобство распределённых систем

---

## 4. Система аутентификации

### 4.1 Кастомная модель пользователя

```python
class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER    = 'manager',    'Менеджер'
        MENTOR     = 'mentor',     'Ментор'
        DIRECTOR   = 'director',   'Руководитель'
        ADMIN      = 'admin',      'Администратор'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MANAGER)
    mentor_profile = models.OneToOneField('people.Mentor', null=True, blank=True, ...)
```

### 4.2 JWT токены

| Параметр | Значение |
|----------|----------|
| **Access Token** | 6 дней |
| **Refresh Token** | 12 дней |
| **Алгоритм** | HS256 |
| **Rotation** | Включена |
| **Blacklist** | Включена |

### 4.3 Endpoints аутентификации

#### POST /api/auth/login/

**Вход:**
```json
{
    "username": "john_doe",
    "password": "secure_password"
}
```

**Ответ (200 OK):**
```json
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "user": {
        "id": "uuid...",
        "username": "john_doe",
        "email": "john@example.com",
        "first_name": "John",
        "last_name": "Doe",
        "role": "manager",
        "role_display": "Менеджер",
        "mentor_profile": null,
        "full_name": "John Doe"
    }
}
```

#### POST /api/auth/token/refresh/

**Вход:**
```json
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

**Ответ (200 OK):**
```json
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

#### POST /api/auth/logout/

**Вход:**
```json
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

**Ответ (200 OK):**
```json
{
    "detail": "Вы успешно вышли из системы"
}
```

### 4.4 Управление профилем

#### GET /api/auth/profile/

Возвращает информацию о текущем пользователе.

#### PUT /api/auth/profile/change-name/

**Вход:**
```json
{
    "first_name": "Jane",
    "last_name": "Smith",
    "middle_name": "Middle"  // опционально
}
```

#### PUT /api/auth/profile/change-password/

**Вход:**
```json
{
    "current_password": "old_password",
    "new_password": "new_secure_password"
}
```

#### DELETE /api/auth/account/delete/

Удаляет аккаунт текущего пользователя.

**Ограничение:** Нельзя удалить единственный активный аккаунт в системе.

---

## 5. Модели данных

### 5.1 Приложение accounts

#### User

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| username | CharField(150) | Имя пользователя |
| email | EmailField | Email |
| first_name | CharField(150) | Имя |
| last_name | CharField(150) | Фамилия |
| role | CharField(20) | Роль (manager/mentor/director/admin) |
| is_active | BooleanField | Активен ли пользователь |
| is_staff | BooleanField | Доступ в админку |
| is_superuser | BooleanField | Суперпользователь |
| mentor_profile | OneToOneField | Связь с профилем ментора |
| date_joined | DateTimeField | Дата регистрации |
| last_login | DateTimeField | Последний вход |

### 5.2 Приложение people

#### Student

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| last_name | CharField(100) | Фамилия |
| first_name | CharField(100) | Имя |
| middle_name | CharField(100) | Отчество (опционально) |
| phone | CharField(30) | Телефон |
| parent_phone | CharField(30) | Телефон родителя (опционально) |
| birth_date | DateField | Дата рождения |
| source | CharField(20) | Источник (instagram/recommendation/signage/website/other) |
| comment | TextField | Комментарий |
| created_at | DateTimeField | Дата создания |
| created_by | ForeignKey(User) | Кто создал |

**Свойства:**
- `age` — вычисляет возраст на основе birth_date
- `get_financial_stats()` — полная финансовая статистика
- `total_invoiced`, `total_paid`, `balance`, `is_overdue`, `overdue_days`, `overdue_amount` — финансовые поля

#### Mentor

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| full_name | CharField(200) | ФИО |
| phone | CharField(30) | Телефон |
| specializations | JSONField | Список специализаций |
| is_active | BooleanField | Активен ли |

### 5.3 Приложение catalog

#### Course

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| name | CharField(200) | Название курса |
| category | CharField(20) | Категория (it/kids/language/other) |
| default_price | PositiveIntegerField | Цена по умолчанию (сомы) |
| duration_months | PositiveSmallIntegerField | Длительность в месяцах |
| is_active | BooleanField | Активен ли курс |

#### Room

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| name | CharField(100) | Название аудитории |
| capacity | PositiveSmallIntegerField | Вместимость |
| is_active | BooleanField | Активна ли |

### 5.4 Приложение groups

#### Group

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| course | ForeignKey(Course) | Курс |
| mentor | ForeignKey(Mentor) | Ментор |
| room | ForeignKey(Room) | Аудитория |
| name | CharField(200) | Название группы |
| group_type | CharField(20) | Тип (regular/individual) |
| default_price | PositiveIntegerField | Цена по умолчанию |
| max_students | PositiveSmallIntegerField | Макс. количество студентов |
| schedule | JSONField | Расписание (JSON) |
| started_at | DateField | Дата начала |
| prep_lesson_at | DateField | Дата подготовительного занятия |
| ended_at | DateField | Дата окончания |
| status | CharField(20) | Статус (recruiting/active/finished/cancelled) |
| created_at | DateTimeField | Дата создания |

**Статусы групп:**
- `recruiting` — Набор студентов
- `active` — Активная группа (идут занятия)
- `finished` — Группа завершила обучение
- `cancelled` — Группа отменена

**Свойства:**
- `active_students_count` — количество активных студентов в группе

#### Schedule

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| group | ForeignKey(Group) | Группа |
| day_of_week | CharField(10) | День недели (monday-sunday) |
| start_time | TimeField | Время начала |
| end_time | TimeField | Время окончания |
| valid_until | DateField | Действует до (опционально) |
| room | ForeignKey(Room) | Аудитория (опционально) |
| note | TextField | Комментарий |
| is_active | BooleanField | Активно ли |
| created_at | DateTimeField | Дата создания |
| updated_at | DateTimeField | Дата обновления |

**Свойства:**
- `duration_minutes` — длительность занятия в минутах
- `is_valid` — действует ли ещё это расписание

#### Enrollment

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| student | ForeignKey(Student) | Студент |
| group | ForeignKey(Group) | Группа |
| custom_price | PositiveIntegerField | Индивидуальная цена |
| first_month_price | PositiveIntegerField | Цена первого месяца |
| status | CharField(20) | Статус |
| enrolled_at | DateField | Дата зачисления |
| exited_at | DateField | Дата выхода (опционально) |
| exit_reason | CharField(20) | Причина выхода |
| exit_comment | TextField | Комментарий к выходу |
| freeze_until | DateField | Заморожен до (опционально) |
| transferred_to | OneToOneField('self') | Переведён в другое зачисление |
| created_by | ForeignKey(User) | Кто создал |
| contract_status | CharField(20) | Статус договора |
| contract_signed_at | DateField | Дата подписания договора |

**Статусы зачисления:**
- `active` — Активен
- `frozen` — Заморожен (временная пауза)
- `completed` — Завершил обучение
- `expelled` — Отчислен
- `transferred` — Перевёлся в другую группу

**Причины выхода:**
- `financial` — Финансовые причины
- `disliked` — Не понравилось
- `completed` — Окончил курс
- `relocated` — Переехал
- `transferred` — Перевёлся
- `other` — Другое

**Статусы договора:**
- `none` — Нет договора
- `signed` — Подписан
- `taken` — Забрал оригинал
- `pending` — Ожидает подписи

**Свойства:**
- `effective_price` — каскадный приоритет цены (custom_price → group.default_price → course.default_price)
- `get_financial_stats()` — полная финансовая статистика
- `total_invoiced`, `total_paid`, `balance`, `is_overdue`, `overdue_days`, `overdue_amount`, `total_pending`

### 5.5 Приложение attendance

#### Attendance

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| enrollment | ForeignKey(Enrollment) | Зачисление (опционально) |
| student | ForeignKey(Student) | Студент |
| group | ForeignKey(Group) | Группа |
| lesson_date | DateField | Дата занятия |
| status | CharField(10) | Статус |
| note | TextField | Комментарий |
| marked_by | ForeignKey(User) | Кто отметил |
| marked_at | DateTimeField | Когда отмечено |

**Статусы посещаемости:**
- `present` — Присутствовал
- `absent` — Отсутствовал
- `late` — Опоздал
- `trial` — Пробное занятие

**Уникальные ограничения:**
- Одно посещение в день для зачисленных студентов
- Одно пробное посещение в день для студента в группе

### 5.6 Приложение finance

#### Invoice

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| mentor | ForeignKey(Mentor) | Ментор (для individual) |
| enrollment | ForeignKey(Enrollment) | Зачисление (опционально) |
| student | ForeignKey(Student) | Студент |
| type | CharField(20) | Тип счёта |
| amount | PositiveIntegerField | Сумма |
| period_start | DateField | Начало периода |
| period_end | DateField | Конец периода |
| due_date | DateField | Дедлайн оплаты |
| note | TextField | Комментарий |
| created_by | ForeignKey(User) | Кто создал |
| created_at | DateTimeField | Дата создания |
| is_cancelled | BooleanField | Отменён ли |
| cancelled_at | DateTimeField | Когда отменён |
| cancelled_by | ForeignKey(User) | Кто отменил |
| cancellation_note | TextField | Причина отмены |

**Типы счетов:**
- `monthly` — Ежемесячный счёт
- `individual` — Индивидуальное занятие
- `manual` — Ручной счёт

**Свойства:**
- `paid_amount` — сумма оплаченного
- `remaining` — остаток к оплате
- `status` — pending/partial/closed/overdue/cancelled
- `overdue_days` — дней просрочки

**Статусы счетов (вычисляемые):**
- `pending` — Ожидает оплаты (дедлайн не прошёл)
- `partial` — Частично оплачен (дедлайн не прошёл)
- `closed` — Полностью оплачен
- `overdue` — Просрочен (дедлайн прошёл, не оплачен)
- `cancelled` — Отменён

#### Payment

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| invoice | ForeignKey(Invoice) | Счёт |
| student | ForeignKey(Student) | Студент |
| amount | PositiveIntegerField | Сумма |
| paid_at | DateField | Дата оплаты |
| accepted_by | ForeignKey(User) | Кто принял |
| created_at | DateTimeField | Дата создания |
| cancellation_status | CharField(20) | Статус отмены |
| cancellation_note | TextField | Комментарий к отмене |
| cancellation_requested_by | ForeignKey(User) | Кто запросил отмену |
| cancelled_by | ForeignKey(User) | Кто отменил |
| cancelled_at | DateTimeField | Когда отменён |

**Статусы отмены платежей:**
- `none` — Нет отмены
- `requested` — Запрошено аннулирование
- `confirmed` — Аннулирован (подтверждено)

#### Expense

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| category | CharField(20) | Категория |
| amount | PositiveIntegerField | Сумма |
| description | TextField | Описание |
| expense_date | DateField | Дата расхода |
| created_by | ForeignKey(User) | Кто создал |
| created_at | DateTimeField | Дата создания |

**Категории расходов:**
- `salary` — Зарплата
- `rent` — Аренда
- `utility` — Коммунальные
- `supply` — Расходники
- `other` — Другое

### 5.7 Приложение audit

#### ActionLog

| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | Первичный ключ |
| user | ForeignKey(User) | Пользователь |
| action | CharField(30) | Тип действия |
| entity_type | CharField(50) | Тип сущности |
| entity_id | UUIDField | ID сущности |
| payload | JSONField | Дополнительные данные |
| created_at | DateTimeField | Дата создания |

**Типы действий:**
- `enrollment_created` — Зачисление создано
- `status_changed` — Смена статуса
- `invoice_created` — Создание счёта
- `invoice_cancelled` — Аннулирование счёта
- `payment_accepted` — Приём платежа
- `payment_cancelled` — Аннулирование платежа
- `price_changed` — Изменение тарифа
- `freeze_set` — Заморозка
- `transfer` — Перевод в группу

**Защита:**
- Нельзя удалить запись (PermissionError)
- Нельзя изменить запись (PermissionError)

---

## 6. API Reference

### 6.1 Общие принципы

- **Формат данных:** JSON
- **Авторизация:** Bearer JWT токен в заголовке `Authorization: Bearer <token>`
- **Пагинация:** PageNumberPagination (20 записей на страницу)
- **Фильтрация:** DjangoFilterBackend, SearchFilter, OrderingFilter
- **Дата/время:** ISO 8601 формат

### 6.2 Стандартные коды ответов

| Код | Описание |
|-----|----------|
| 200 | Успешный запрос |
| 201 | Ресурс создан |
| 204 | Ресурс удалён (без тела ответа) |
| 400 | Ошибка валидации |
| 401 | Не авторизован |
| 403 | Нет прав доступа |
| 404 | Ресурс не найден |
| 500 | Внутренняя ошибка сервера |

### 6.3 Пагинация

**Запрос:**
```
GET /api/people/students/?page=1&page_size=20
```

**Ответ:**
```json
{
    "count": 150,
    "next": "http://api/people/students/?page=2",
    "previous": null,
    "results": [...]
}
```

### 6.4 Фильтрация и поиск

**Примеры:**

```
GET /api/people/students/?source=instagram&search=Иванов&ordering=-created_at
GET /api/groups/groups/?status=active&course=<uuid>&mentor=<uuid>
GET /api/finance/invoices/?student=<uuid>&type=monthly&status=overdue
GET /api/attendance/?group=<uuid>&lesson_date__gte=2024-03-01&lesson_date__lte=2024-03-31
```

---

## 7. Финансовая система

### 7.1 Обзор

Финансовая система автоматически рассчитывает:
- Задолженности студентов
- Просроченные платежи
- Балансы по зачислениям
- Финансовую статистику

### 7.2 Расчёт финансовых показателей

#### Для Enrollment (Зачисление)

```python
def get_financial_stats():
    # 1. Собираем все не отменённые счета
    invoices_qs = self.invoices.filter(is_cancelled=False)
    
    # 2. Считаем общую сумму счетов
    total_invoiced = sum(invoice.amount for invoice in invoices_qs)
    
    # 3. Считаем сумму оплат (только не отменённые платежи)
    total_paid = sum(payment.amount for payment in payments 
                     if payment.cancellation_status == NONE)
    
    # 4. Находим просроченные счета
    overdue_invoices = [
        inv for inv in invoices_qs 
        if inv.status in ['overdue', 'partial'] and inv.due_date < today
    ]
    
    # 5. Рассчитываем показатели
    balance = total_invoiced - total_paid
    is_overdue = len(overdue_invoices) > 0
    overdue_since = min(inv.due_date for inv in overdue_invoices)
    overdue_days = (today - overdue_since).days
    overdue_amount = sum(inv.remaining for inv in overdue_invoices)
    total_pending = sum(inv.remaining for inv in pending_invoices)
```

#### Для Student (Студент)

Агрегирует данные по всем активным зачислениям студента:

```python
def get_financial_stats():
    active_enrollments = self.enrollments.filter(
        status__in=[ACTIVE, FROZEN]
    )
    
    # Суммируем по всем зачислениям
    total_invoiced = sum(enrollment.total_invoiced for enrollment in active_enrollments)
    total_paid = sum(enrollment.total_paid for enrollment in active_enrollments)
    # ... и так далее
```

### 7.3 API финансовой статистики

#### GET /api/groups/enrollments/{id}/financial-stats/

**Ответ:**
```json
{
    "total_invoiced": 15000,
    "total_paid": 10000,
    "balance": 5000,
    "is_overdue": true,
    "overdue_since": "2024-02-10",
    "overdue_days": 43,
    "overdue_amount": 5000,
    "total_pending": 8000,
    "overdue_invoices_count": 2
}
```

#### GET /api/people/students/{id}/financial-stats/

**Ответ:**
```json
{
    "total_invoiced": 25000,
    "total_paid": 15000,
    "balance": 10000,
    "is_overdue": true,
    "overdue_since": "2024-02-10",
    "overdue_days": 43,
    "overdue_amount": 8000,
    "total_pending": 12000,
    "overdue_invoices_count": 3,
    "active_enrollments_count": 2
}
```

#### GET /api/finance/stats/?date_from=2024-03-01&date_to=2024-03-31

**Ответ:**
```json
{
    "total_invoices": 50,
    "total_invoice_amount": 250000,
    "total_paid": 200000,
    "total_remaining": 50000,
    "total_expenses": 80000,
    "net_profit": 120000,
    "overdue_invoices": 5,
    "overdue_amount": 25000
}
```

### 7.4 Логика расчёта просрочки

1. **Начало просрочки:** следующий день после `due_date`
2. **Длительность просрочки:** `(сегодня - due_date).days`
3. **Сумма просрочки:** сумма `remaining` по всем просроченным счетам
4. **Учитываются только:**
   - Счета со статусом `overdue` или `partial`
   - Платежи со статусом `cancellation_status=none`
   - Не отменённые счета (`is_cancelled=False`)

### 7.5 Двухэтапная отмена платежей

**Процесс:**

1. **Запрос отмены** (любой авторизованный пользователь):
   ```
   POST /api/payments/{id}/request-cancel/
   ```
   Статус меняется на `requested`

2. **Подтверждение отмены** (только Director/Admin):
   ```
   POST /api/payments/{id}/confirm-cancel/
   ```
   Статус меняется на `confirmed`

**Цель:** Предотвращение случайных отмен, требование двойного контроля.

---

## 8. Система аудита

### 8.1 Назначение

Система аудита логирует все значимые действия в системе для:
- Отслеживания изменений
- Расследования инцидентов
- Соответствия требованиям
- Анализа активности пользователей

### 8.2 Автоматическое логирование

Логи создаются автоматически через Django сигналы:

| Событие | Сигнал | Action |
|---------|--------|--------|
| Создание счёта | `post_save, sender=Invoice, created=True` | `INVOICE_CREATED` |
| Отмена счёта | `post_save, sender=Invoice, is_cancelled=True` | `INVOICE_CANCELLED` |
| Приём платежа | `post_save, sender=Payment, created=True` | `PAYMENT_ACCEPTED` |
| Создание зачисления | `post_save, sender=Enrollment, created=True` | `ENROLLMENT_CREATED` |
| Изменение статуса | `post_save, sender=Enrollment, status_changed` | `STATUS_CHANGED` |
| Заморозка | `post_save, sender=Enrollment, freeze_until_changed` | `FREEZE_SET` |
| Перевод в группу | `post_save, sender=Enrollment, transferred` | `TRANSFER` |

### 8.3 Payload структура

Примеры payload для разных действий:

**Создание счёта:**
```json
{
    "student_id": "uuid...",
    "amount": 5000,
    "period_start": "2024-03-01",
    "period_end": "2024-03-31",
    "due_date": "2024-03-10"
}
```

**Изменение статуса зачисления:**
```json
{
    "old_status": "active",
    "new_status": "expelled",
    "exit_reason": "financial"
}
```

**Приём платежа:**
```json
{
    "invoice_id": "uuid...",
    "student_id": "uuid...",
    "amount": 2500,
    "paid_at": "2024-03-15"
}
```

### 8.4 API аудита

#### GET /api/audit/logs/

**Доступ:** Только Director и Admin

**Параметры фильтрации:**
- `user` — ID пользователя
- `action` — Тип действия
- `entity_type` — Тип сущности
- `entity_id` — ID сущности
- `date_from` — Дата от
- `date_to` — Дата до
- `ordering` — Сортировка

**Ответ:**
```json
{
    "count": 100,
    "next": "...",
    "previous": null,
    "results": [
        {
            "id": "uuid...",
            "user": "uuid...",
            "user_name": "Иван Иванов",
            "user_username": "ivan_doe",
            "action": "invoice_created",
            "action_display": "Создание счёта",
            "entity_type": "Invoice",
            "entity_id": "uuid...",
            "payload": {...},
            "created_at": "2024-03-19T10:30:00Z"
        }
    ]
}
```

#### GET /api/audit/logs/{id}/

**Доступ:** Только Director и Admin

Возвращает детальную информацию о конкретном логе.

### 8.5 Защита логов

Модель `ActionLog` имеет встроенную защиту:

```python
def delete(self, *args, **kwargs):
    raise PermissionError("ActionLog cannot be deleted")

def save(self, *args, **kwargs):
    if self.pk and ActionLog.objects.filter(pk=self.pk).exists():
        raise PermissionError("ActionLog cannot be modified")
    super().save(*args, **kwargs)
```

---

## 9. Бизнес-процессы

### 9.1 Жизненный цикл студента

```
1. Регистрация студента
   └─> POST /api/people/students/create/
   
2. Зачисление в группу
   └─> POST /api/groups/enrollments/create/
   
3. Обучение
   ├─> Отметка посещаемости: POST /api/attendance/
   ├─> Выставление счетов: POST /api/finance/invoices/create/
   └─> Приём платежей: POST /api/finance/payments/create/
   
4. Завершение
   ├─> Нормальное: status = 'completed'
   ├─> Отчисление: POST /api/groups/enrollments/{id}/exit/
   ├─> Заморозка: POST /api/groups/enrollments/{id}/freeze/
   └─> Перевод: POST /api/groups/enrollments/{id}/transfer/
```

### 9.2 Процесс зачисления

1. **Проверка студента:**
   - Существует ли студент
   - Не зачислен ли уже в эту группу

2. **Создание зачисления:**
   ```json
   {
       "student_id": "uuid...",
       "group_id": "uuid...",
       "custom_price": 4500,      // опционально
       "first_month_price": 4000, // опционально
       "contract_status": "pending"
   }
   ```

3. **Автоматическое логирование:**
   - Создаётся ActionLog с действием `ENROLLMENT_CREATED`

4. **Определение цены:**
   - Если указан `custom_price` — используется он
   - Иначе берётся `group.default_price`
   - Иначе берётся `course.default_price`

### 9.3 Процесс выставления счёта

1. **Создание счёта:**
   ```json
   {
       "enrollment_id": "uuid...",  // опционально для manual
       "student_id": "uuid...",
       "type": "monthly",
       "amount": 5000,
       "period_start": "2024-03-01",
       "period_end": "2024-03-31",
       "due_date": "2024-03-10",
       "note": "Оплата за март"
   }
   ```

2. **Валидация:**
   - Студент существует
   - Enrollment существует (для monthly)
   - `period_start < period_end`
   - `due_date >= period_start`

3. **Автоматическое логирование:**
   - Создаётся ActionLog с действием `INVOICE_CREATED`

4. **Расчёт статуса:**
   - При создании: `pending`
   - После частичной оплаты: `partial`
   - После полной оплаты: `closed`
   - После просрочки: `overdue`

### 9.4 Процесс приёма платежа

1. **Создание платежа:**
   ```json
   {
       "invoice_id": "uuid...",
       "student_id": "uuid...",
       "amount": 2500,
       "paid_at": "2024-03-15"
   }
   ```

2. **Валидация:**
   - Счёт существует
   - Счёт не отменён
   - Сумма не превышает остаток

3. **Автоматическое логирование:**
   - Создаётся ActionLog с действием `PAYMENT_ACCEPTED`

4. **Обновление статуса счёта:**
   - Пересчитывается `paid_amount`
   - Обновляется `status`

### 9.5 Процесс отметки посещаемости

#### Одиночная запись

```json
{
    "enrollment_id": "uuid...",  // опционально для trial
    "student_id": "uuid...",
    "group_id": "uuid...",
    "lesson_date": "2024-03-19",
    "status": "present",
    "note": ""
}
```

#### Массовое создание

```json
{
    "group_id": "uuid...",
    "lesson_date": "2024-03-19",
    "attendances": [
        {"student_id": "uuid-1", "status": "present"},
        {"student_id": "uuid-2", "status": "absent", "note": "Болеет"},
        {"student_id": "uuid-3", "status": "late", "note": "Опоздал"}
    ]
}
```

#### Пробное занятие

```json
{
    "student_id": "uuid...",
    "group_id": "uuid...",
    "lesson_date": "2024-03-19",
    "status": "trial",
    "note": "Понравилось, хочет продолжить"
}
```

### 9.6 Процесс отчисления

1. **Запрос отчисления:**
   ```json
   {
       "exit_reason": "financial",
       "exit_comment": "Не может оплатить",
       "exited_at": "2024-03-19"
   }
   ```

2. **Валидация:**
   - Статус должен быть `active` или `frozen`

3. **Обновление записи:**
   - `status = 'expelled'`
   - Устанавливаются `exit_reason`, `exit_comment`, `exited_at`

4. **Автоматическое логирование:**
   - Создаётся ActionLog с действием `STATUS_CHANGED`

### 9.7 Процесс заморозки

1. **Запрос заморозки:**
   ```json
   {
       "freeze_until": "2024-06-01"
   }
   ```

2. **Валидация:**
   - Статус должен быть `active`

3. **Обновление записи:**
   - `status = 'frozen'`
   - Устанавливается `freeze_until`

4. **Автоматическое логирование:**
   - Создаётся ActionLog с действием `FREEZE_SET`

### 9.8 Процесс перевода в другую группу

1. **Запрос перевода:**
   ```json
   {
       "new_group_id": "uuid..."
   }
   ```

2. **Валидация:**
   - Статус должен быть `active`
   - Новая группа существует

3. **Создание нового зачисления:**
   - Копируются `custom_price`, `first_month_price`, `contract_status`

4. **Обновление старого зачисления:**
   - `status = 'transferred'`
   - `transferred_to = new_enrollment`
   - `exited_at = today`
   - `exit_reason = 'transferred'`

5. **Автоматическое логирование:**
   - Создаётся ActionLog с действием `TRANSFER`

---

## 10. Развёртывание и настройка

### 10.1 Требования

- Python 3.10+
- PostgreSQL 13+ (рекомендуется)
- pip и virtualenv

### 10.2 Установка

```bash
# Клонирование репозитория
git clone <repository-url>
cd itruncoursar-backend

# Создание виртуального окружения
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Установка зависимостей
pip install -r requirements.txt

# Создание .env файла
cp .env.example .env
# Отредактируйте .env с вашими настройками
```

### 10.3 Настройка .env

```env
# Безопасность
SECRET_KEY=your-super-secret-key-change-in-production
DEBUG=True

# База данных
DB_NAME=itruncoursar_db
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432

# Разрешённые хосты
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com
```

### 10.4 Миграции

```bash
# Применение миграций
python manage.py migrate

# Создание суперпользователя
python manage.py createsuperuser

# Сбор статических файлов (production)
python manage.py collectstatic
```

### 10.5 Запуск сервера

```bash
# Development
python manage.py runserver

# Production (с gunicorn)
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

### 10.6 Тестирование

```bash
# Запуск всех тестов
pytest

# Запуск тестов с покрытием
pytest --cov=.

# Запуск конкретных тестов
pytest groups/tests.py::TestEnrollmentFinancialStats -v

# Запуск тестов по приложениям
pytest accounts/tests.py -v
pytest people/tests.py -v
pytest groups/tests.py -v
pytest finance/tests.py -v
pytest attendance/tests.py -v
pytest audit/tests.py -v
pytest catalog/tests.py -v
```

### 10.7 Swagger документация

После запуска сервера документация доступна по адресу:

```
http://localhost:8000/api/docs/
```

OpenAPI схема:
```
http://localhost:8000/api/schema/
```

### 10.8 Django Admin

```
http://localhost:8000/admin/
```

**Настроенные модели в админке:**
- User (с ролями и правами)
- Student (с источниками и возрастом)
- Mentor (со специализациями)
- Course (с категориями)
- Room (с вместимостью)
- Group (с статусами и студентами)
- Enrollment (с финансами и статусами)
- Schedule (с расписанием)
- Invoice (с платежами и статусами)
- Payment (со статусами отмены)
- Expense (с категориями)

### 10.9 Production настройки

**Безопасность:**
```python
DEBUG = False
SECRET_KEY = <secure-random-key>
ALLOWED_HOSTS = ['your-domain.com']

# HTTPS
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
```

**База данных:**
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT'),
    }
}
```

**CORS:**
```python
CORS_ALLOWED_ORIGINS = [
    'https://your-frontend-domain.com',
]
CORS_ALLOW_CREDENTIALS = True
```

### 10.10 Резервное копирование

```bash
# Дамп базы данных
python manage.py dumpdata --format=json --indent=2 > backup_$(date +%Y%m%d).json

# Восстановление из дампа
python manage.py loaddata backup_20240319.json
```

---

## Приложение A. Словарь терминов

| Термин | Определение |
|--------|-------------|
| **Enrollment** | Зачисление студента в группу |
| **Invoice** | Счёт на оплату |
| **Payment** | Платёж по счёту |
| **Expense** | Расход организации |
| **Attendance** | Запись о посещении занятия |
| **Schedule** | Элемент расписания группы |
| **ActionLog** | Запись в журнале аудита |
| **Overdue** | Просроченный (о счёте) |
| **Trial** | Пробное занятие |

---

## Приложение B. Часто задаваемые вопросы

### B.1 Как работает каскадное ценообразование?

Цена для студента определяется по приоритету:
1. `custom_price` в Enrollment (индивидуальная цена)
2. `default_price` в Group (цена группы)
3. `default_price` в Course (цена курса)

### B.2 Можно ли удалить студента с зачислениями?

Нет. Система защищает целостность данных — нельзя удалить студента, если у него есть активные зачисления.

### B.3 Как аннулировать платёж?

Двухэтапный процесс:
1. Любой пользователь создаёт запрос (`request-cancel`)
2. Director/Admin подтверждает (`confirm-cancel`)

### B.4 Кто может просматривать логи аудита?

Только пользователи с ролями **Director** или **Admin**.

### B.5 Как рассчитывается процент посещаемости?

```
attendance_rate = (present + late) / total * 100
```

### B.6 Какие есть категории расходов?

**Основные:**
- `salary` — Зарплата
- `rent` — Аренда
- `utility` — Коммунальные
- `supply` — Расходники
- `books` — Учебные материалы и книги
- `marketing` — Маркетинг и реклама
- `equipment` — Оборудование
- `software` — ПО и сервисы
- `training` — Обучение сотрудников
- `transport` — Транспортные расходы
- `food` — Питание
- `maintenance` — Техническое обслуживание
- `taxes` — Налоги и сборы
- `other` — Другое

### B.7 Какие есть типы доходов?

- `book_sale` — Продажа книг
- `material_sale` — Продажа материалов
- `individual_consultation` — Индивидуальная консультация
- `corporate_training` — Корпоративное обучение
- `donation` — Пожертвование
- `refund` — Возврат
- `other` — Другое

### B.8 Как получить статистику по моей роли?

См. раздел **11. Статистика и дашборды** ниже.

---

## 11. Статистика и дашборды

### 11.1 Обзор

Приложение `dashboards` предоставляет специализированные дашборды для каждой роли:

| Роль | Эндпоинты | Описание |
|------|-----------|----------|
| **Владелец** | `/api/dashboards/owner/*` | Финансы, метрики, продажи, риски |
| **Менеджер** | `/api/dashboards/manager/*` | Студенты, группы, задачи, финансы |
| **Ментор** | `/api/dashboards/mentor/*` | Группы, расписание, посещаемость |
| **Админ** | `/api/dashboards/admin/*` | Система, пользователи, операции |

### 11.2 Дашборд владельца

**Финансовая статистика:**
```
GET /api/dashboards/owner/financial/
```
- Выручка, расходы, прибыль
- Дебиторская задолженность
- Динамика роста

**Бизнес-метрики:**
```
GET /api/dashboards/owner/business-metrics/
```
- Количество студентов и групп
- Заполняемость групп
- Топ курсов

**Продажи:**
```
GET /api/dashboards/owner/sales/
```
- Источники студентов
- Конверсия из пробных в зачисления

**Риски:**
```
GET /api/dashboards/owner/risks/
```
- Топ должников
- Просрочка по группам
- Прогноз выручки

**Эффективность менторов:**
```
GET /api/dashboards/owner/mentor-effectiveness/
```

### 11.3 Дашборд менеджера

**Студенты:**
```
GET /api/dashboards/manager/students/
```

**Финансы:**
```
GET /api/dashboards/manager/finance/
```

**Группы:**
```
GET /api/dashboards/manager/groups/
```

**Посещаемость:**
```
GET /api/dashboards/manager/attendance/
```

**Задачи на день:**
```
GET /api/dashboards/manager/tasks/
```

### 11.4 Дашборд ментора

**Мои группы:**
```
GET /api/dashboards/mentor/groups/
```

**Расписание:**
```
GET /api/dashboards/mentor/schedule/
```

**Посещаемость:**
```
GET /api/dashboards/mentor/attendance/
```

**Учебный процесс:**
```
GET /api/dashboards/mentor/teaching/
```

**Индивидуальные занятия:**
```
GET /api/dashboards/mentor/individual/
```

**Детали студентов:**
```
GET /api/dashboards/mentor/student-details/
```

### 11.5 Дашборд администратора

**Системная активность:**
```
GET /api/dashboards/admin/system-activity/
```

**Активность пользователей:**
```
GET /api/dashboards/admin/user-activity/
```

**Контроль операций:**
```
GET /api/dashboards/admin/operations-control/
```

**Пользователи:**
```
GET /api/dashboards/admin/users/
```

### 11.6 Параметры запросов

Все endpoints поддерживают:
- `date_from` / `date_to` — диапазон дат
- `period` — предустановленный период (`today`, `week`, `month`, `quarter`, `year`)

Подробная документация: `docs/dashboards_API.md`

---

## Приложение C. История изменений

### Версия 1.1.0 (Март 2025)

**Новые возможности:**
- Расширенные категории расходов (14 категорий)
- Модель Income для учёта прочих доходов (продажа книг, консультации)
- Приложение dashboards с дашбордами для всех ролей
- 20+ новых endpoints статистики
- Полная Swagger документация для статистики
- Тесты для всех endpoints статистики

**Дашборды:**
- Владелец: финансы, бизнес-метрики, продажи, риски, эффективность менторов
- Менеджер: студенты, финансы, группы, посещаемость, задачи
- Ментор: группы, расписание, посещаемость, учебный процесс
- Администратор: системная активность, пользователи, контроль операций

### Версия 1.0.0 (Март 2024)

- Базовая функциональность CRM
- Аутентификация и авторизация
- Управление студентами и группами
- Финансовый учёт
- Система аудита
- Swagger документация

---

**Документ создан:** 26 марта 2025 г.  
**Последнее обновление:** 26 марта 2025 г.  
**Версия документации:** 1.1.0  
**Проект:** IT Run Academy CRM  
**Фреймворк:** Django 6.0.3 + Django REST Framework 3.16.1

**Файлы документации:**
- `PROJECT_DOCUMENTATION.md` — Основная документация проекта
- `dashboards_API.md` — Документация по статистике и дашбордам
- `FINANCIAL_TRACKING.md` — Финансовая система учёта
- `CRM_Specification.docx` — Спецификация CRM
