# Дашборды и Статистика — Документация

## Обзор

Приложение `dashboards` предоставляет специализированные дашборды для каждой роли пользователя в системе:
- **Владелец (Director)** — финансово-стратегическая картина бизнеса
- **Менеджер (Manager)** — операционная работа со студентами и группами
- **Ментор (Mentor)** — учебный процесс и посещаемость
- **Администратор (Admin)** — системная активность и контроль операций

---

## URL Structure

```
Base: /api/dashboards/

=== ВЛАДЕЛЕЦ (Director) ===
GET /api/dashboards/owner/financial/           — Финансовая статистика
GET /api/dashboards/owner/business-metrics/    — Бизнес-метрики
GET /api/dashboards/owner/sales/               — Статистика продаж
GET /api/dashboards/owner/risks/               — Финансовые риски
GET /api/dashboards/owner/mentor-effectiveness/— Эффективность менторов

=== МЕНЕДЖЕР (Manager) ===
GET /api/dashboards/manager/students/          — Статистика студентов
GET /api/dashboards/manager/finance/           — Операционная финансовая статистика
GET /api/dashboards/manager/groups/            — Статистика групп
GET /api/dashboards/manager/attendance/        — Статистика посещаемости
GET /api/dashboards/manager/tasks/             — Задачи на день

=== МЕНТОР (Mentor) ===
GET /api/dashboards/mentor/groups/             — Мои группы
GET /api/dashboards/mentor/schedule/           — Расписание
GET /api/dashboards/mentor/attendance/         — Посещаемость
GET /api/dashboards/mentor/teaching/           — Учебный процесс
GET /api/dashboards/mentor/individual/         — Индивидуальные занятия
GET /api/dashboards/mentor/student-details/    — Детали студентов

=== АДМИНИСТРАТОР (Admin) ===
GET /api/dashboards/admin/system-activity/     — Системная активность
GET /api/dashboards/admin/user-activity/       — Активность пользователей
GET /api/dashboards/admin/operations-control/  — Контроль операций
GET /api/dashboards/admin/users/               — Пользователи системы
```

---

## Параметры запросов

Все endpoints поддерживают следующие параметры (где применимо):

| Параметр | Тип | Описание |
|----------|-----|----------|
| `date_from` | DATE | Дата начала периода (YYYY-MM-DD) |
| `date_to` | DATE | Дата окончания периода (YYYY-MM-DD) |
| `period` | STRING | Предустановленный период: `today`, `week`, `month`, `quarter`, `year` |

Если параметры не указаны, используется период по умолчанию (30 дней).

---

## Дашборд Владельца (Director)

### Финансовая статистика

**Endpoint:** `GET /api/statistics/owner/financial/`

**Ответ:**
```json
{
    "total_revenue": 125000.00,
    "total_invoice_amount": 150000.00,
    "total_paid": 120000.00,
    "total_other_income": 5000.00,
    "total_expenses": 80000.00,
    "expenses_by_category": {
        "salary": 50000.00,
        "rent": 20000.00,
        "marketing": 5000.00,
        "books": 5000.00
    },
    "net_profit": 45000.00,
    "profit_margin": 36.00,
    "accounts_receivable": 30000.00,
    "overdue_receivable": 15000.00,
    "overdue_invoices_count": 5,
    "revenue_growth": 12.50
}
```

**Поля:**
- `total_revenue` — Общая выручка (платежи + прочие доходы)
- `total_invoice_amount` — Сумма всех выставленных счетов
- `total_paid` — Сумма оплаченных счетов
- `total_other_income` — Прочие доходы (книги, консультации)
- `total_expenses` — Общие расходы
- `expenses_by_category` — Расходы по категориям
- `net_profit` — Чистая прибыль
- `profit_margin` — Рентабельность в %
- `accounts_receivable` — Дебиторская задолженность
- `overdue_receivable` — Просроченная задолженность
- `overdue_invoices_count` — Количество просроченных счетов
- `revenue_growth` — Рост выручки к предыдущему периоду %

---

### Бизнес-метрики

**Endpoint:** `GET /api/statistics/owner/business-metrics/`

**Ответ:**
```json
{
    "total_students": 150,
    "active_students": 120,
    "new_students_this_period": 25,
    "student_churn_rate": 5.50,
    "student_retention_rate": 94.50,
    "total_groups": 18,
    "active_groups": 15,
    "avg_group_size": 8.5,
    "group_capacity_utilization": 75.00,
    "avg_revenue_per_student": 4500.00,
    "top_courses_by_students": [
        {"id": "uuid", "name": "Python Developer", "student_count": 45}
    ],
    "top_courses_by_revenue": [
        {"id": "uuid", "name": "Python Developer", "revenue": 225000}
    ]
}
```

---

### Статистика продаж

**Endpoint:** `GET /api/statistics/owner/sales/`

**Ответ:**
```json
{
    "new_students_by_source": {
        "instagram": 10,
        "recommendation": 8,
        "website": 5,
        "signage": 2
    },
    "trial_to_enrollment_conversion": 65.00,
    "total_trials_this_period": 40,
    "total_enrollments_this_period": 26,
    "enrollment_funnel": {
        "trials": 40,
        "enrollments": 26
    }
}
```

---

### Финансовые риски

**Endpoint:** `GET /api/statistics/owner/risks/`

**Параметры запроса:**

| Параметр | Тип | Описание |
|----------|-----|----------|
| `date_from` | DATE | Дата начала периода для план/факт (YYYY-MM-DD) |
| `date_to` | DATE | Дата окончания периода для план/факт (YYYY-MM-DD) |
| `period` | STRING | Предустановленный период: `today`, `week`, `month`, `quarter`, `year` |

Если параметры не указаны, используется текущий месяц.

**Примеры:**
```
GET /api/statistics/owner/risks/
GET /api/statistics/owner/risks/?period=month
GET /api/statistics/owner/risks/?date_from=2024-01-01&date_to=2024-12-31
GET /api/statistics/owner/risks/?period=quarter
```

**Ответ:**
```json
{
    "top_debtors": [
        {
            "id": "uuid",
            "name": "Иванов Иван",
            "balance": 15000,
            "overdue_days": 45
        }
    ],
    "detailed_debtors": [
        {
            "id": "uuid",
            "name": "Иванов Иван",
            "phone": "+996555123456",
            "balance": 15000,
            "overdue_amount": 10000,
            "overdue_days": 45,
            "overdue_since": "2024-02-01",
            "invoices_count": 2,
            "last_payment_date": "2024-01-15",
            "last_payment_amount": 5000
        }
    ],
    "overdue_by_days": {
        ">7": 25000.00,
        ">14": 18000.00,
        ">30": 10000.00
    },
    "next_month_revenue_forecast": 180000.00,
    "plan_fact": [
        {
            "month": "2024-01",
            "plan": 180000.00,
            "fact": 175000.00,
            "variance": -5000.00,
            "variance_percent": 97.22
        },
        {
            "month": "2024-02",
            "plan": 185000.00,
            "fact": 190000.00,
            "variance": 5000.00,
            "variance_percent": 102.70
        },
        {
            "month": "2024-03",
            "plan": 200000.00,
            "fact": 185000.00,
            "variance": -15000.00,
            "variance_percent": 92.50
        }
    ],
    "expenses_by_category": {
        "salary": 50000.00,
        "rent": 20000.00,
        "utility": 5000.00,
        "supply": 3000.00,
        "marketing": 10000.00,
        "equipment": 0,
        "software": 2000.00,
        "training": 5000.00,
        "transport": 1000.00,
        "food": 0,
        "maintenance": 2000.00,
        "taxes": 8000.00,
        "books": 1000.00,
        "other": 500.00,
        "total": 108000.00
    },
    "expenses_total": 108000.00,
    "expenses_previous_month": 95000.00,
    "expenses_growth": 13.68
}
```

**Поля:**
- `top_debtors` — Топ-10 должников по балансу
- `detailed_debtors` — Подробная информация обо всех должниках:
  - `id` — UUID студента
  - `name` — ФИО студента
  - `phone` — Телефон
  - `balance` — Общий баланс (все неоплаченные счета)
  - `overdue_amount` — Просроченная сумма
  - `overdue_days` — Дней просрочки
  - `overdue_since` — Дата начала просрочки
  - `invoices_count` — Количество неоплаченных счетов
  - `last_payment_date` — Дата последнего платежа
  - `last_payment_amount` — Сумма последнего платежа
- `overdue_by_days` — Просрочка по периодам (>7, >14, >30 дней)
- `next_month_revenue_forecast` — Прогноз выручки на следующий месяц (сумма effective_price активных зачислений)
- `plan_fact` — План/факт анализ по месяцам:
  - `month` — Месяц в формате YYYY-MM
  - `plan` — Плановая выручка (сумма effective_price всех активных зачислений на начало месяца)
  - `fact` — Фактическая выручка (сумма оплат за месяц)
  - `variance` — Отклонение (fact - plan)
  - `variance_percent` — Процент выполнения плана
- `expenses_by_category` — Расходы по категориям за текущий месяц
- `expenses_total` — Общие расходы за текущий месяц
- `expenses_previous_month` — Расходы за предыдущий месяц
- `expenses_growth` — Рост расходов к предыдущему месяцу (%)

**Примечание:** План рассчитывается как сумма `effective_price` всех активных зачислений на начало каждого месяца. Факт — сумма всех оплат, полученных в течение месяца.

---

### Эффективность менторов

**Endpoint:** `GET /api/statistics/owner/mentor-effectiveness/`

**Параметры запроса:**

| Параметр | Тип | Описание |
|----------|-----|----------|
| `date_from` | DATE | Дата начала периода (YYYY-MM-DD) |
| `date_to` | DATE | Дата окончания периода (YYYY-MM-DD) |
| `period` | STRING | Предустановленный период: `today`, `week`, `month`, `quarter`, `year` |

Если параметры не указаны, используется период по умолчанию (30 дней).

**Примеры:**
```
GET /api/statistics/owner/mentor-effectiveness/
GET /api/statistics/owner/mentor-effectiveness/?period=month
GET /api/statistics/owner/mentor-effectiveness/?date_from=2024-01-01&date_to=2024-12-31
```

**Ответ:**
```json
{
    "mentors_stats": [
        {
            "id": "uuid",
            "full_name": "Менторов Алексей",
            "groups_count": 3,
            "students_count": 24,
            "attendance_rate": 85.50
        }
    ],
    "avg_students_per_mentor": 15.5,
    "avg_attendance_per_mentor": 82.30
}
```

**Поля:**
- `mentors_stats` — Список статистики по менторам:
  - `id` — UUID ментора
  - `full_name` — ФИО ментора
  - `groups_count` — Количество активных групп
  - `students_count` — Количество студентов в группах
  - `attendance_rate` — Посещаемость за выбранный период (%)
- `avg_students_per_mentor` — Среднее количество студентов на ментора
- `avg_attendance_per_mentor` — Средняя посещаемость по всем менторам (%)

---

## Дашборд Менеджера (Manager)

### Статистика студентов

**Endpoint:** `GET /api/statistics/manager/students/`

**Ответ:**
```json
{
    "new_students_this_week": 8,
    "students_on_freeze": 3,
    "students_exiting_soon": 5,
    "students_without_contract": 12,
    "students_to_contact": [
        {
            "id": "uuid",
            "name": "Иванов Иван",
            "phone": "+996555123456",
            "overdue_amount": 5000,
            "overdue_days": 15
        }
    ]
}
```

---

### Операционная финансовая статистика

**Endpoint:** `GET /api/statistics/manager/finance/`

**Ответ:**
```json
{
    "unpaid_invoices": [
        {
            "id": "uuid",
            "student": "Иванов Иван",
            "amount": 5000,
            "remaining": 2500,
            "due_date": "2024-03-10",
            "status": "partial"
        }
    ],
    "overdue_invoices": [...],
    "payments_today": 15000.00,
    "payments_this_week": 45000.00,
    "invoices_to_create": [
        {
            "enrollment_id": "uuid",
            "student": "Петров Петр",
            "group": "Python-1",
            "effective_price": 5000
        }
    ]
}
```

---

### Статистика групп

**Endpoint:** `GET /api/statistics/manager/groups/`

**Ответ:**
```json
{
    "groups_in_recruiting": [
        {"id": "uuid", "name": "Python-2", "course": "Python Developer", "students": 5, "max_students": 12}
    ],
    "groups_starting_soon": [
        {"id": "uuid", "name": "Java-1", "started_at": "2024-04-01"}
    ],
    "low_fill_groups": [
        {"id": "uuid", "name": "Web-1", "students": 3, "max_students": 10, "fill_percent": 30.0}
    ],
    "groups_finishing_this_month": [
        {"id": "uuid", "name": "Python-Base", "ended_at": "2024-03-25"}
    ]
}
```

---

### Статистика посещаемости

**Endpoint:** `GET /api/statistics/manager/attendance/`

**Ответ:**
```json
{
    "attendance_yesterday": {
        "Python-1": {"present": 10, "absent": 2, "late": 1}
    },
    "attendance_today": {...},
    "low_attendance_students": [
        {"id": "uuid", "name": "Сидоров Сидор", "group": "Python-1", "attendance_rate": 45.0}
    ],
    "trials_today": [
        {"id": "uuid", "student": "Новиков Новик", "group": "Python-2", "phone": "+996555999888"}
    ],
    "trials_this_week": [...]
}
```

---

### Задачи на день

**Endpoint:** `GET /api/statistics/manager/tasks/`

**Ответ:**
```json
{
    "calls_to_make": [
        {
            "id": "uuid",
            "name": "Должников Долг",
            "phone": "+996555777666",
            "overdue_amount": 8000,
            "overdue_days": 21,
            "priority": "high"
        }
    ],
    "meetings_today": [
        {"time": "14:00", "student": "Новиков Новик", "group": "Python-2", "type": "Пробное занятие"}
    ],
    "pending_applications": 0
}
```

---

## Дашборд Ментора (Mentor)

### Мои группы

**Endpoint:** `GET /api/statistics/mentor/groups/`

**Требование:** У пользователя должен быть `mentor_profile`

**Ответ:**
```json
{
    "my_groups": [
        {
            "id": "uuid",
            "name": "Python-1",
            "course": "Python Developer",
            "students": 10,
            "schedule": [{"day": "monday", "time": "18:00"}]
        }
    ],
    "my_groups_count": 2,
    "total_students": 18
}
```

---

### Расписание

**Endpoint:** `GET /api/statistics/mentor/schedule/`

**Ответ:**
```json
{
    "schedule_today": [
        {"group": "Python-1", "room": "Room 101", "start_time": "18:00", "end_time": "20:00"}
    ],
    "schedule_this_week": [
        {"date": "2024-03-26", "day": "Tuesday", "group": "Python-1", "start_time": "18:00", "end_time": "20:00"}
    ],
    "schedule_next_week": [...]
}
```

---

### Посещаемость

**Endpoint:** `GET /api/statistics/mentor/attendance/`

**Ответ:**
```json
{
    "group_attendance": [
        {"group": "Python-1", "total_lessons": 24, "attendance_rate": 85.5}
    ],
    "absent_students": [
        {"name": "Прогулов Прогул", "group": "Python-1", "absent_rate": 45.0}
    ],
    "late_students": [
        {"name": "Опоздалов Опозд", "group": "Python-1", "late_rate": 35.0}
    ]
}
```

---

### Учебный процесс

**Endpoint:** `GET /api/statistics/mentor/teaching/`

**Ответ:**
```json
{
    "lessons_conducted": 48,
    "teaching_hours": 72,
    "students_finishing_soon": [
        {"name": "Завершаев Заверш", "group": "Python-1", "days_left": 15}
    ],
    "students_falling_behind": [
        {"name": "Отстаев Отста", "group": "Python-1", "attendance_rate": 45.0}
    ]
}
```

---

### Индивидуальные занятия

**Endpoint:** `GET /api/statistics/mentor/individual/`

**Ответ:**
```json
{
    "individual_students": [
        {"id": "uuid", "name": "Индивидуалов Индив", "group": "Indiv-1", "price": 8000}
    ],
    "individual_invoices": [
        {"id": "uuid", "student": "Индивидуалов Индив", "amount": 8000, "remaining": 0, "due_date": "2024-03-10", "status": "closed"}
    ]
}
```

---

### Детали студентов

**Endpoint:** `GET /api/statistics/mentor/student-details/`

**Ответ:**
```json
{
    "student_contacts": [
        {"id": "uuid", "name": "Студентов Студент", "phone": "+996555123456", "parent_phone": "+996700123456"}
    ],
    "enrollment_statuses": [
        {"student": "Студентов Студент", "group": "Python-1", "status": "Активен", "contract_status": "Подписан"}
    ],
    "financial_statuses": [
        {"student": "Студентов Студент", "balance": 0, "is_overdue": false, "overdue_amount": 0}
    ]
}
```

---

## Дашборд Администратора (Admin)

### Системная активность

**Endpoint:** `GET /api/statistics/admin/system-activity/`

**Требование:** Роль `director` или `admin`

**Ответ:**
```json
{
    "logs_today": 156,
    "logs_this_week": 892,
    "logs_by_action": {
        "enrollment_created": 25,
        "payment_accepted": 48,
        "invoice_created": 35,
        "status_changed": 12
    },
    "deleted_records": []
}
```

---

### Активность пользователей

**Endpoint:** `GET /api/statistics/admin/user-activity/`

**Ответ:**
```json
{
    "active_users": [
        {"id": "uuid", "username": "manager", "name": "Менеджеров Менеджер", "role": "manager", "last_login": "2024-03-26T10:30:00Z"}
    ],
    "users_by_role": {
        "director": 1,
        "admin": 2,
        "manager": 5,
        "mentor": 8
    },
    "new_users_this_week": [...],
    "last_login_by_user": [...]
}
```

---

### Контроль операций

**Endpoint:** `GET /api/statistics/admin/operations-control/`

**Ответ:**
```json
{
    "pending_payment_cancellations": [
        {
            "id": "uuid",
            "student": "Студентов Студент",
            "amount": 2500,
            "note": "Ошибка при вводе",
            "requested_by": "Менеджеров Менеджер",
            "requested_at": "2024-03-26T09:00:00Z"
        }
    ],
    "cancelled_invoices": [...],
    "cancelled_payments": [...],
    "status_changes": [...]
}
```

---

### Пользователи системы

**Endpoint:** `GET /api/statistics/admin/users/`

**Ответ:**
```json
{
    "users_list": [
        {
            "id": "uuid",
            "username": "director",
            "name": "Директоров Директор",
            "email": "director@example.com",
            "role": "Руководитель",
            "is_active": true,
            "mentor_profile": null
        }
    ],
    "user_activity": [
        {
            "id": "uuid",
            "username": "manager",
            "name": "Менеджеров Менеджер",
            "last_login": "2024-03-26T10:30:00Z",
            "logs_count": 45
        }
    ]
}
```

---

## Тестирование

Все endpoints покрыты тестами в файле `statistics/tests.py`.

**Запуск тестов:**
```bash
pytest statistics/tests.py -v
```

**Тестовые классы:**
- `TestOwnerStatistics` — тесты дашборда владельца
- `TestManagerStatistics` — тесты дашборда менеджера
- `TestMentorStatistics` — тесты дашборда ментора
- `TestAdminStatistics` — тесты дашборда администратора
- `TestIncomeExpense` — тесты доходов и расходов

---

## Модели данных

### Expense (Расходы)

**Новые категории:**
- `marketing` — Маркетинг и реклама
- `equipment` — Оборудование
- `software` — ПО и сервисы
- `training` — Обучение сотрудников
- `transport` — Транспортные расходы
- `food` — Питание
- `maintenance` — Техническое обслуживание
- `taxes` — Налоги и сборы
- `books` — Учебные материалы и книги

### Income (Доходы)

**Типы доходов:**
- `book_sale` — Продажа книг
- `material_sale` — Продажа материалов
- `individual_consultation` — Индивидуальная консультация
- `corporate_training` — Корпоративное обучение
- `donation` — Пожертвование
- `refund` — Возврат (отмена расхода)
- `other` — Другое

---

## Swagger документация

После запуска сервера документация доступна по адресу:
```
http://localhost:8000/api/docs/
```

**Теги API:**
- `statistics/owner` — Дашборд владельца
- `statistics/manager` — Дашборд менеджера
- `statistics/mentor` — Дашборд ментора
- `statistics/admin` — Дашборд администратора

---

## Обновление документации проекта

См. основной файл документации: `PROJECT_DOCUMENTATION.md`

---

**Документ создан:** 26 марта 2025 г.  
**Версия:** 1.0.0  
**Приложение:** statistics
