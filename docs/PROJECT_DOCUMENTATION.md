# BACKEND.md — IT Run Academy CRM

## Stack
- Django 6.0.3 + DRF 3.16.1, Python 3.10+
- PostgreSQL (prod) / SQLite (dev)
- Simple JWT (access: 6d, refresh: 12d, rotation + blacklist)
- All PKs: UUID

## Base URL
```
/api/
```
Auth: `Authorization: Bearer <access_token>`  
Pagination: `{ count, next, previous, results }` — 20/page  
Dates: ISO 8601

---

## Roles & Permissions

| Role | Права |
|---|---|
| `director` | Всё + confirm-cancel платежей + audit logs |
| `admin` | Всё + confirm-cancel платежей + audit logs |
| `manager` | Студенты, группы, финансы, посещаемость |
| `mentor` | Просмотр групп + отметка посещаемости |

---

## Apps & Models

### accounts · User
`role`: manager / mentor / director / admin  
`mentor_profile`: OneToOne → people.Mentor (nullable)

### people · Student
```
last_name, first_name, middle_name(opt)
phone, parent_phone(opt)
birth_date, source(instagram|recommendation|signage|website|other)
comment, created_at, created_by → User
```
Computed: `age`, `get_financial_stats()`

### people · Mentor
```
full_name, phone
specializations: JSONField
is_active: bool
```

### catalog · Course
```
name, category(it|kids|language|other)
default_price(som), duration_months, is_active
```

### catalog · Room
```
name, capacity, is_active
```

### groups · Group
```
course → Course, mentor → Mentor, room → Room
name, group_type(regular|individual)
default_price, max_students
schedule: JSONField
started_at, prep_lesson_at, ended_at
status: recruiting | active | finished | cancelled
```
Computed: `active_students_count`

### groups · Schedule
```
group → Group, day_of_week(monday-sunday)
start_time, end_time, valid_until(opt)
room(opt), note, is_active
```
Computed: `duration_minutes`, `is_valid`

### groups · Enrollment
```
student → Student, group → Group
custom_price(opt), first_month_price(opt)
status: active | frozen | completed | expelled | transferred
enrolled_at, exited_at(opt), exit_reason, exit_comment
freeze_until(opt)
transferred_to → self (OneToOne, opt)
contract_status: none | signed | taken | pending
contract_signed_at(opt), created_by → User
```
Price priority: `custom_price` → `group.default_price` → `course.default_price`  
Computed: `effective_price`, `get_financial_stats()`

### attendance · Attendance
```
enrollment → Enrollment (opt, null for trial)
student → Student, group → Group
lesson_date, status(present|absent|late|trial)
note, marked_by → User, marked_at
```
Constraints: одно посещение в день на enrollment; одно trial в день на student+group

### finance · Invoice
```
enrollment(opt), student → Student, mentor(opt)
type: monthly | individual | manual
amount, period_start, period_end, due_date, note
created_by → User, created_at
is_cancelled, cancelled_at, cancelled_by, cancellation_note
```
Computed status: `pending` | `partial` | `closed` | `overdue` | `cancelled`  
Computed: `paid_amount`, `remaining`, `overdue_days`

### finance · Payment
```
invoice → Invoice, student → Student
amount, paid_at, accepted_by → User, created_at
cancellation_status: none | requested | confirmed
cancellation_note, cancellation_requested_by, cancelled_by, cancelled_at
```

### finance · Expense
```
category: salary|rent|utility|supply|other (+9 more)
amount, description, expense_date
created_by → User, created_at
```

### audit · ActionLog
```
user → User, action(str), entity_type, entity_id: UUID
payload: JSONField, created_at
```
**Immutable** — delete/save raises PermissionError.  
Auto-created via signals on: enrollment_created, status_changed, invoice_created, invoice_cancelled, payment_accepted, payment_cancelled, price_changed, freeze_set, transfer

---

## API Endpoints

### Auth `/api/auth/`
```
POST   login/                   { username, password } → { access, refresh, user }
POST   token/refresh/           { refresh } → { access }
POST   logout/                  { refresh }
GET    profile/
PUT    profile/change-name/     { first_name, last_name, middle_name? }
PUT    profile/change-password/ { current_password, new_password }
DELETE account/delete/          (нельзя удалить единственный активный аккаунт)
```

### Students `/api/people/students/`
```
GET    /                        ?search=&source=&ordering=
POST   create/
GET    <uuid>/
PUT    <uuid>/update/
DELETE <uuid>/delete/           (нельзя удалить при активных зачислениях)
GET    <uuid>/financial-stats/
```

### Mentors `/api/people/mentors/`
```
GET    /    POST create/    GET <uuid>/    PUT <uuid>/update/    DELETE <uuid>/delete/
```

### Courses `/api/catalog/courses/`  Rooms `/api/catalog/rooms/`
```
GET /    POST create/    GET <uuid>/    PUT <uuid>/update/    DELETE <uuid>/delete/
```

### Groups `/api/groups/groups/`
```
GET    /                        ?status=&course=&mentor=
POST   create/
GET    <uuid>/
PUT    <uuid>/update/
DELETE <uuid>/delete/
GET    <uuid>/schedules/
```

### Schedules `/api/groups/schedules/`
```
GET /    POST create/    GET <uuid>/    PUT <uuid>/update/
```

### Enrollments `/api/groups/enrollments/`
```
GET    /
POST   create/           { student_id, group_id, custom_price?, first_month_price?, contract_status? }
GET    <uuid>/
PUT    <uuid>/update/
POST   <uuid>/exit/      { exit_reason, exit_comment, exited_at }  — статус active|frozen
POST   <uuid>/freeze/    { freeze_until }                          — статус active
POST   <uuid>/transfer/  { new_group_id }                         — статус active
GET    <uuid>/financial-stats/
```

**Transfer** создаёт новое зачисление (копирует цены), старому ставит `transferred`.

### Attendance `/api/attendance/`
```
GET    /                        ?group=&lesson_date__gte=&lesson_date__lte=
POST   /                        одиночная запись
POST   bulk/                    { group_id, lesson_date, attendances: [{student_id, status, note?}] }
GET    stats/
GET    <uuid>/
PUT    <uuid>/update/
DELETE <uuid>/delete/
```

### Invoices `/api/finance/invoices/`
```
GET    /                        ?student=&type=&status=
POST   create/
GET    <uuid>/
PUT    <uuid>/update/
DELETE <uuid>/delete/
POST   <uuid>/cancel/           { cancellation_note }
```

### Payments `/api/finance/payments/`
```
GET    /
POST   create/                  { invoice_id, student_id, amount, paid_at }
GET    <uuid>/
POST   <uuid>/request-cancel/   { cancellation_note }   — любой авторизованный
POST   <uuid>/confirm-cancel/   — только director/admin
```

### Expenses `/api/finance/expenses/`
```
GET /    POST create/    GET <uuid>/    DELETE <uuid>/delete/
```

### Finance Stats
```
GET /api/finance/stats/         ?date_from=&date_to=
→ { total_invoices, total_invoice_amount, total_paid, total_remaining,
    total_expenses, net_profit, overdue_invoices, overdue_amount }
```

### Audit `/api/audit/logs/` — только director/admin
```
GET    /    ?user=&action=&entity_type=&entity_id=&date_from=&date_to=&ordering=
GET    <uuid>/
```

### Dashboards
```
GET /api/groups/dashboards/general/
GET /api/groups/dashboards/students/
GET /api/groups/dashboards/groups/
GET /api/groups/dashboards/mentors/

GET /api/dashboards/owner/financial/
GET /api/dashboards/owner/business-metrics/
GET /api/dashboards/owner/sales/
GET /api/dashboards/owner/risks/
GET /api/dashboards/owner/mentor-effectiveness/

GET /api/dashboards/manager/students/
GET /api/dashboards/manager/finance/
GET /api/dashboards/manager/groups/
GET /api/dashboards/manager/attendance/
GET /api/dashboards/manager/tasks/

GET /api/dashboards/mentor/groups/
GET /api/dashboards/mentor/schedule/
GET /api/dashboards/mentor/attendance/
GET /api/dashboards/mentor/teaching/
GET /api/dashboards/mentor/individual/
GET /api/dashboards/mentor/student-details/

GET /api/dashboards/admin/system-activity/
GET /api/dashboards/admin/user-activity/
GET /api/dashboards/admin/operations-control/
GET /api/dashboards/admin/users/
```
Все поддерживают: `?date_from=&date_to=` или `?period=today|week|month|quarter|year`

---

## Financial Stats Response Shape

**Enrollment & Student:**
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
  "overdue_invoices_count": 2,
  "active_enrollments_count": 2  // только для Student
}
```

**Overdue logic:**
- Считаются только `is_cancelled=False` счета
- Только payments с `cancellation_status=none`
- `overdue` = `due_date < today` AND `remaining > 0`

---

## Key Business Rules

- Студента нельзя удалить при активных зачислениях
- Платёж нельзя создать на сумму больше `invoice.remaining`
- Платёж нельзя создать на отменённый счёт
- ActionLog нельзя изменить или удалить
- Единственный активный аккаунт нельзя удалить
- `exit` / `freeze` / `transfer` — только для `active` (freeze: только active; exit: active|frozen)
- Два пользователя не могут быть привязаны к одному Mentor (`OneToOne`)