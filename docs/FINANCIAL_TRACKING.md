# Финансовая система учёта оплат и просрочек

## Обзор

Добавлена система автоматического расчёта задолженностей и просрочек для студентов и зачислений.

## Новые возможности

### 1. Автоматический расчёт финансовых показателей

**Для Enrollment (Зачисление):**
- `total_invoiced` — общая сумма всех счетов
- `total_paid` — общая сумма оплат
- `balance` — баланс (положительный = должен студент)
- `is_overdue` — есть ли просрочка
- `overdue_since` — дата начала самой ранней просрочки
- `overdue_days` — сколько дней длится просрочка
- `overdue_amount` — сумма задолженности по просроченным счетам
- `total_pending` — общая сумма к оплате (по всем активным счетам)

**Для Student (Студент):**
- Все те же поля, что и у Enrollment, но агрегированные по всем активным зачислениям
- `active_enrollments_count` — количество активных зачислений

**Для Invoice (Счёт):**
- `overdue_days` — количество дней просрочки (0 если не просрочен)

### 2. Новые API endpoint'ы

#### Финансовая статистика зачисления
```
GET /api/groups/enrollments/{id}/financial-stats/
```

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

#### Финансовая статистика студента
```
GET /api/people/students/{id}/financial-stats/
```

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

#### Детальная информация о счёте (обновлено)
```
GET /api/finance/invoices/{id}/
```

**Добавлено поле:**
- `overdue_days` — дней просрочки

#### Детальная информация о зачислении (обновлено)
```
GET /api/groups/enrollments/{id}/
```

**Добавлены поля:**
- `total_invoiced`
- `total_paid`
- `balance`
- `is_overdue`
- `overdue_days`
- `overdue_amount`
- `total_pending`

#### Детальная информация о студенте (обновлено)
```
GET /api/people/students/{id}/
```

**Добавлены поля:**
- `total_invoiced`
- `total_paid`
- `balance`
- `is_overdue`
- `overdue_days`
- `overdue_amount`

## Логика расчётов

### Статус счёта
- `closed` — оплачен полностью
- `partial` — частично оплачен (дедлайн не прошёл)
- `overdue` — просрочен (дедлайн прошёл, оплата не полная или отсутствует)
- `pending` — ожидает оплаты (дедлайн не прошёл)
- `cancelled` — отменён

### Расчёт просрочки
Просрочка начинается на следующий день после `due_date`, если счёт не оплачен полностью.

### Учёт платежей
- Учитываются только платежи со статусом `cancellation_status=none`
- Отменённые платежи не учитываются
- Отменённые счета не учитываются

## Тесты

Все новые функции покрыты тестами:

```bash
# Тесты финансовой статистики зачисления
pytest groups/tests.py::TestEnrollmentFinancialStats -v

# Тесты финансовой статистики студента
pytest people/tests.py::TestStudentFinancialStats -v

# Тесты свойств модели Enrollment
pytest groups/tests.py::TestEnrollmentFinancialProperties -v
```

## Swagger документация

Документация автоматически обновляется и доступна по адресу:
```
GET /api/schema/swagger/
```

Новые endpoint'ы помечены тегами:
- `people` — Финансовая статистика студента
- `groups` — Финансовая статистика зачисления
- `finance` — Просрочка по счетам

## Примеры использования на фронтенде

### Проверка студента на просрочку
```javascript
// GET /api/people/students/{id}/financial-stats/
const stats = await api.get(`/students/${id}/financial-stats/`);

if (stats.is_overdue) {
    console.log(`Просрочка: ${stats.overdue_days} дн.`);
    console.log(`Сумма задолженности: ${stats.overdue_amount} сом`);
}
```

### Отображение баланса в списке студентов
```javascript
// GET /api/people/students/{id}/
const student = await api.get(`/students/${id}/`);

if (student.balance > 0) {
    console.log(`Должен: ${student.balance} сом`);
}
```

### Список счетов с просрочкой
```javascript
// GET /api/finance/invoices/
const invoices = await api.get('/invoices/');

invoices.results.forEach(invoice => {
    if (invoice.overdue_days > 0) {
        console.log(`Счёт ${invoice.id} просрочен на ${invoice.overdue_days} дн.`);
    }
});
```

## Миграции

Миграции не требуются — все новые поля являются вычисляемыми свойствами моделей.
