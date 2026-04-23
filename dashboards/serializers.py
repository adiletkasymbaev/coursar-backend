from rest_framework import serializers
from decimal import Decimal


# ==================== HELPER SERIALIZERS ====================

class ExpenseByCategoryItemSerializer(serializers.Serializer):
    """Элемент расходов по категории"""
    category = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class TopCourseByStudentsSerializer(serializers.Serializer):
    """Топ курс по студентам"""
    id = serializers.CharField()
    name = serializers.CharField()
    student_count = serializers.IntegerField()


class TopCourseByRevenueSerializer(serializers.Serializer):
    """Топ курс по выручке"""
    id = serializers.CharField()
    name = serializers.CharField()
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2)


class NewStudentsBySourceSerializer(serializers.Serializer):
    """Новые студенты по источникам"""
    source = serializers.CharField()
    count = serializers.IntegerField()


class EnrollmentFunnelSerializer(serializers.Serializer):
    """Воронка зачислений"""
    trials = serializers.IntegerField()
    enrollments = serializers.IntegerField()


class OverdueByDaysSerializer(serializers.Serializer):
    """Просрочка по дням"""
    period = serializers.CharField()  # >7, >14, >30
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class TopDebtorSerializer(serializers.Serializer):
    """Топ должник"""
    id = serializers.CharField()
    name = serializers.CharField()
    balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    overdue_days = serializers.IntegerField()


class MentorStatItemSerializer(serializers.Serializer):
    """Статистика ментора"""
    id = serializers.CharField()
    full_name = serializers.CharField()
    groups_count = serializers.IntegerField()
    students_count = serializers.IntegerField()
    attendance_rate = serializers.DecimalField(max_digits=6, decimal_places=2)


class GroupInRecruitingSerializer(serializers.Serializer):
    """Группа в наборе"""
    id = serializers.CharField()
    name = serializers.CharField()
    course = serializers.CharField()
    students = serializers.IntegerField()
    max_students = serializers.IntegerField()


class GroupStartingSoonSerializer(serializers.Serializer):
    """Группа, начинающаяся скоро"""
    id = serializers.CharField()
    name = serializers.CharField()
    started_at = serializers.DateField()


class LowFillGroupSerializer(serializers.Serializer):
    """Группа с низкой заполняемостью"""
    id = serializers.CharField()
    name = serializers.CharField()
    students = serializers.IntegerField()
    max_students = serializers.IntegerField()
    fill_percent = serializers.DecimalField(max_digits=5, decimal_places=1)


class GroupFinishingSerializer(serializers.Serializer):
    """Группа, завершающаяся в этом месяце"""
    id = serializers.CharField()
    name = serializers.CharField()
    ended_at = serializers.DateField()


class AttendanceByGroupSerializer(serializers.Serializer):
    """Посещаемость по группе"""
    present = serializers.IntegerField()
    absent = serializers.IntegerField()
    late = serializers.IntegerField()


class LowAttendanceStudentSerializer(serializers.Serializer):
    """Студент с низкой посещаемостью"""
    id = serializers.CharField()
    name = serializers.CharField()
    group = serializers.CharField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=1)


class TrialTodaySerializer(serializers.Serializer):
    """Пробное занятие на сегодня"""
    id = serializers.CharField()
    student = serializers.CharField()
    group = serializers.CharField()
    phone = serializers.CharField()


class TrialWeekSerializer(serializers.Serializer):
    """Пробное занятие на неделю"""
    id = serializers.CharField()
    student = serializers.CharField()
    group = serializers.CharField()
    lesson_date = serializers.DateField()


class StudentToContactSerializer(serializers.Serializer):
    """Студент для обзвона"""
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    overdue_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    overdue_days = serializers.IntegerField()
    priority = serializers.CharField()


class UnpaidInvoiceSerializer(serializers.Serializer):
    """Неоплаченный счёт"""
    id = serializers.CharField()
    student = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    remaining = serializers.DecimalField(max_digits=12, decimal_places=2)
    due_date = serializers.DateField()
    status = serializers.CharField()


class InvoiceToCreateSerializer(serializers.Serializer):
    """Счёт к созданию"""
    enrollment_id = serializers.CharField()
    student = serializers.CharField()
    group = serializers.CharField()
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2)


class CallToMakeSerializer(serializers.Serializer):
    """Звонок для совершения"""
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    overdue_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    overdue_days = serializers.IntegerField()
    priority = serializers.CharField()


class MeetingTodaySerializer(serializers.Serializer):
    """Встреча на сегодня"""
    time = serializers.CharField()
    student = serializers.CharField()
    group = serializers.CharField()
    type = serializers.CharField()


class ScheduleTodaySerializer(serializers.Serializer):
    """Расписание на сегодня"""
    group = serializers.CharField()
    room = serializers.CharField()
    start_time = serializers.CharField()
    end_time = serializers.CharField()


class ScheduleWeekSerializer(serializers.Serializer):
    """Расписание на неделю"""
    date = serializers.DateField()
    day = serializers.CharField()
    group = serializers.CharField()
    start_time = serializers.CharField()
    end_time = serializers.CharField()


class MyGroupSerializer(serializers.Serializer):
    """Моя группа (ментор)"""
    id = serializers.CharField()
    name = serializers.CharField()
    course = serializers.CharField()
    students = serializers.IntegerField()
    schedule = serializers.ListField(
        child=serializers.DictField(),
        help_text="Расписание занятий (JSON)"
    )


class GroupAttendanceItemSerializer(serializers.Serializer):
    """Посещаемость группы"""
    group = serializers.CharField()
    total_lessons = serializers.IntegerField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=1)


class AbsentStudentSerializer(serializers.Serializer):
    """Отсутствующий студент"""
    name = serializers.CharField()
    group = serializers.CharField()
    absent_rate = serializers.DecimalField(max_digits=5, decimal_places=1)


class LateStudentSerializer(serializers.Serializer):
    """Опаздывающий студент"""
    name = serializers.CharField()
    group = serializers.CharField()
    late_rate = serializers.DecimalField(max_digits=5, decimal_places=1)


class StudentFinishingSoonSerializer(serializers.Serializer):
    """Студент, завершающий скоро"""
    name = serializers.CharField()
    group = serializers.CharField()
    days_left = serializers.IntegerField()


class StudentFallingBehindSerializer(serializers.Serializer):
    """Отстающий студент"""
    name = serializers.CharField()
    group = serializers.CharField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=1)


class IndividualStudentSerializer(serializers.Serializer):
    """Индивидуальный студент"""
    id = serializers.CharField()
    name = serializers.CharField()
    group = serializers.CharField()
    price = serializers.DecimalField(max_digits=12, decimal_places=2)


class IndividualInvoiceSerializer(serializers.Serializer):
    """Счёт индивидуального занятия"""
    id = serializers.CharField()
    student = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    remaining = serializers.DecimalField(max_digits=12, decimal_places=2)
    due_date = serializers.DateField()
    status = serializers.CharField()


class StudentContactSerializer(serializers.Serializer):
    """Контакт студента"""
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    parent_phone = serializers.CharField()


class EnrollmentStatusItemSerializer(serializers.Serializer):
    """Статус зачисления"""
    student = serializers.CharField()
    group = serializers.CharField()
    status = serializers.CharField()
    contract_status = serializers.CharField()


class FinancialStatusItemSerializer(serializers.Serializer):
    """Финансовый статус"""
    student = serializers.CharField()
    balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    is_overdue = serializers.BooleanField()
    overdue_amount = serializers.DecimalField(max_digits=12, decimal_places=2)


class ActiveUserSerializer(serializers.Serializer):
    """Активный пользователь"""
    id = serializers.CharField()
    username = serializers.CharField()
    name = serializers.CharField()
    role = serializers.CharField()
    last_login = serializers.DateTimeField()


class NewUserSerializer(serializers.Serializer):
    """Новый пользователь"""
    id = serializers.CharField()
    username = serializers.CharField()
    name = serializers.CharField()
    role = serializers.CharField()
    date_joined = serializers.DateTimeField()


class LastLoginUserSerializer(serializers.Serializer):
    """Пользователь с последним входом"""
    id = serializers.CharField()
    username = serializers.CharField()
    name = serializers.CharField()
    role = serializers.CharField()
    last_login = serializers.CharField()


class PendingCancellationSerializer(serializers.Serializer):
    """Ожидающая отмена платежа"""
    id = serializers.CharField()
    student = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    note = serializers.CharField()
    requested_by = serializers.CharField()
    requested_at = serializers.DateTimeField()


class CancelledInvoiceItemSerializer(serializers.Serializer):
    """Отменённый счёт"""
    id = serializers.CharField()
    student = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    cancelled_by = serializers.CharField(allow_null=True)
    cancelled_at = serializers.DateTimeField(allow_null=True)
    note = serializers.CharField()


class CancelledPaymentItemSerializer(serializers.Serializer):
    """Отменённый платёж"""
    id = serializers.CharField()
    student = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    cancelled_by = serializers.CharField(allow_null=True)
    cancelled_at = serializers.DateTimeField(allow_null=True)


class ActionLogPayloadSerializer(serializers.Serializer):
    """Payload для лога действий"""
    old_status = serializers.CharField(allow_null=True)
    new_status = serializers.CharField(allow_null=True)
    exit_reason = serializers.CharField(allow_null=True)
    freeze_until = serializers.CharField(allow_null=True)
    transferred_to = serializers.CharField(allow_null=True)
    old_group_id = serializers.CharField(allow_null=True)
    new_group_id = serializers.CharField(allow_null=True)


class StatusChangeLogSerializer(serializers.Serializer):
    """Лог изменения статуса"""
    id = serializers.CharField()
    user = serializers.CharField()
    entity_type = serializers.CharField()
    entity_id = serializers.CharField()
    payload = ActionLogPayloadSerializer()
    created_at = serializers.DateTimeField()


class UserListItemSerializer(serializers.Serializer):
    """Элемент списка пользователей"""
    id = serializers.CharField()
    username = serializers.CharField()
    name = serializers.CharField()
    email = serializers.CharField()
    role = serializers.CharField()
    is_active = serializers.BooleanField()
    mentor_profile = serializers.CharField(allow_null=True)


class UserActivityItemSerializer(serializers.Serializer):
    """Элемент активности пользователя"""
    id = serializers.CharField()
    username = serializers.CharField()
    name = serializers.CharField()
    last_login = serializers.CharField()
    logs_count = serializers.IntegerField()


# ==================== OWNER DASHBOARD SERIALIZERS ====================

class OwnerFinancialStatsSerializer(serializers.Serializer):
    """Финансовая статистика для владельца"""
    # Выручка
    total_revenue = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Общая выручка за период (оплаченные счета + прочие доходы)"
    )
    total_invoice_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Сумма всех выставленных счетов"
    )
    total_paid = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Сумма оплаченных счетов"
    )
    total_other_income = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Прочие доходы (книги, консультации и т.д.)"
    )

    # Расходы и прибыль
    total_expenses = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Общие расходы"
    )
    expenses_by_category = serializers.DictField(
        child=serializers.DecimalField(max_digits=12, decimal_places=2),
        help_text="Расходы по категориям (salary, rent, marketing...)"
    )
    net_profit = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Чистая прибыль (выручка - расходы)"
    )
    profit_margin = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Рентабельность в %"
    )

    # Задолженности
    accounts_receivable = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Дебиторская задолженность (сумма неоплаченных счетов)"
    )
    overdue_receivable = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Просроченная дебиторская задолженность"
    )
    overdue_invoices_count = serializers.IntegerField(
        help_text="Количество просроченных счетов"
    )

    # Динамика
    revenue_growth = serializers.DecimalField(
        max_digits=6, decimal_places=2, allow_null=True,
        help_text="Рост выручки к предыдущему периоду %"
    )


class OwnerBusinessMetricsSerializer(serializers.Serializer):
    """Бизнес-метрики для владельца"""
    # Студенты
    total_students = serializers.IntegerField(help_text="Всего студентов")
    active_students = serializers.IntegerField(help_text="Активных студентов")
    new_students_this_period = serializers.IntegerField(help_text="Новых студентов за период")
    student_churn_rate = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Коэффициент отчислений %"
    )
    student_retention_rate = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Коэффициент удержания %"
    )

    # Группы
    total_groups = serializers.IntegerField(help_text="Всего групп")
    active_groups = serializers.IntegerField(help_text="Активных групп")
    avg_group_size = serializers.DecimalField(
        max_digits=5, decimal_places=1,
        help_text="Средний размер группы"
    )
    group_capacity_utilization = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Заполняемость групп %"
    )

    # Финансы на студента
    avg_revenue_per_student = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Средний чек на студента"
    )

    # Курсы
    top_courses_by_students = serializers.ListField(
        child=TopCourseByStudentsSerializer(),
        help_text="Топ курсов по количеству студентов"
    )
    top_courses_by_revenue = serializers.ListField(
        child=TopCourseByRevenueSerializer(),
        help_text="Топ курсов по выручке"
    )


class OwnerSalesStatsSerializer(serializers.Serializer):
    """Статистика продаж для владельца"""
    # Источники
    new_students_by_source = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="Новые студенты по источникам (instagram, recommendation...)"
    )
    trial_to_enrollment_conversion = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Конверсия из пробных в зачисления %"
    )

    # Продажи
    total_trials_this_period = serializers.IntegerField(help_text="Пробных занятий за период")
    total_enrollments_this_period = serializers.IntegerField(help_text="Зачислений за период")

    # Воронка
    enrollment_funnel = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="Воронка: trials -> enrollments"
    )


class PlanFactItemSerializer(serializers.Serializer):
    """План/факт по месяцу"""
    month = serializers.CharField(help_text="Месяц в формате YYYY-MM")
    plan = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Плановая выручка")
    fact = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Фактическая выручка (оплаты)")
    variance = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Отклонение (fact - plan)")
    variance_percent = serializers.DecimalField(max_digits=6, decimal_places=2, help_text="Процент выполнения плана")


class DetailedDebtorSerializer(serializers.Serializer):
    """Подробная информация о должнике"""
    id = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Общий баланс")
    overdue_amount = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Просроченная сумма")
    overdue_days = serializers.IntegerField(help_text="Дней просрочки")
    overdue_since = serializers.DateField(help_text="Дата начала просрочки")
    invoices_count = serializers.IntegerField(help_text="Количество неоплаченных счетов")
    last_payment_date = serializers.DateField(help_text="Дата последнего платежа", allow_null=True)
    last_payment_amount = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Сумма последнего платежа", allow_null=True)


class ExpenseByCategorySerializer(serializers.Serializer):
    """Расходы по категориям"""
    salary = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Зарплата")
    rent = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Аренда")
    utility = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Коммунальные")
    supply = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Расходники")
    marketing = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Маркетинг")
    equipment = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Оборудование")
    software = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="ПО и сервисы")
    training = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Обучение")
    transport = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Транспорт")
    food = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Питание")
    maintenance = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Обслуживание")
    taxes = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Налоги")
    books = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Учебные материалы")
    other = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Другое")
    total = serializers.DecimalField(max_digits=12, decimal_places=2, help_text="Итого расходов")


class OwnerRiskStatsSerializer(serializers.Serializer):
    """Финансовые риски для владельца"""
    # Должники
    top_debtors = serializers.ListField(
        child=TopDebtorSerializer(),
        help_text="Студенты с наибольшей задолженностью (топ-10)"
    )

    # Подробные должники
    detailed_debtors = serializers.ListField(
        child=DetailedDebtorSerializer(),
        help_text="Подробная информация о всех должниках"
    )

    # Просрочки
    overdue_by_days = serializers.DictField(
        child=serializers.DecimalField(max_digits=12, decimal_places=2),
        help_text="Просрочка по периодам (>7, >14, >30 дней)"
    )

    # Прогноз
    next_month_revenue_forecast = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Прогнозируемая выручка на следующий месяц"
    )

    # План/факт
    plan_fact = serializers.ListField(
        child=PlanFactItemSerializer(),
        help_text="План/факт по месяцам (текущий + 6 будущих)"
    )

    # Расходы
    expenses_by_category = serializers.DictField(
        help_text="Расходы по категориям за текущий месяц"
    )
    expenses_total = serializers.FloatField(
        help_text="Общие расходы за текущий месяц"
    )
    expenses_previous_month = serializers.FloatField(
        help_text="Расходы за предыдущий месяц"
    )
    expenses_growth = serializers.FloatField(
        help_text="Рост расходов к предыдущему месяцу %"
    )


class OwnerMentorEffectivenessSerializer(serializers.Serializer):
    """Эффективность менторов для владельца"""
    mentors_stats = serializers.ListField(
        child=MentorStatItemSerializer(),
        help_text="Статистика по менторам"
    )
    avg_students_per_mentor = serializers.DecimalField(
        max_digits=5, decimal_places=1,
        help_text="Среднее количество студентов на ментора"
    )
    avg_attendance_per_mentor = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Средняя посещаемость по группам ментора %"
    )


# ==================== MANAGER DASHBOARD SERIALIZERS ====================

class ManagerStudentStatsSerializer(serializers.Serializer):
    """Статистика студентов для менеджера"""
    new_students_this_week = serializers.IntegerField(help_text="Новых студентов за неделю")
    students_on_freeze = serializers.IntegerField(help_text="Студентов на заморозке")
    students_exiting_soon = serializers.IntegerField(help_text="Студентов, завершающих обучение")
    students_without_contract = serializers.IntegerField(help_text="Студентов без договора")
    students_to_contact = serializers.ListField(
        child=StudentToContactSerializer(),
        help_text="Студенты для обзвона (с просрочкой)"
    )


class ManagerFinanceStatsSerializer(serializers.Serializer):
    """Операционная финансовая статистика для менеджера"""
    unpaid_invoices = serializers.ListField(
        child=UnpaidInvoiceSerializer(),
        help_text="Неоплаченные счета (список)"
    )
    overdue_invoices = serializers.ListField(
        child=UnpaidInvoiceSerializer(),
        help_text="Просроченные счета для обзвона"
    )
    payments_today = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Поступления за сегодня"
    )
    payments_this_week = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Поступления за неделю"
    )
    invoices_to_create = serializers.ListField(
        child=InvoiceToCreateSerializer(),
        help_text="Счета к выставлению в ближайшее время"
    )


class ManagerGroupStatsSerializer(serializers.Serializer):
    """Статистика групп для менеджера"""
    groups_in_recruiting = serializers.ListField(
        child=GroupInRecruitingSerializer(),
        help_text="Группы в наборе (нужно добирать)"
    )
    groups_starting_soon = serializers.ListField(
        child=GroupStartingSoonSerializer(),
        help_text="Группы, где скоро начало занятий"
    )
    low_fill_groups = serializers.ListField(
        child=LowFillGroupSerializer(),
        help_text="Группы с заполняемостью <50%"
    )
    groups_finishing_this_month = serializers.ListField(
        child=GroupFinishingSerializer(),
        help_text="Завершающиеся группы в этом месяце"
    )


class ManagerAttendanceStatsSerializer(serializers.Serializer):
    """Статистика посещаемости для менеджера"""
    attendance_yesterday = serializers.DictField(
        child=AttendanceByGroupSerializer(),
        help_text="Посещаемость за вчера по группам"
    )
    attendance_today = serializers.DictField(
        child=AttendanceByGroupSerializer(),
        help_text="Посещаемость за сегодня по группам"
    )
    low_attendance_students = serializers.ListField(
        child=LowAttendanceStudentSerializer(),
        help_text="Студенты с посещаемостью <50% за месяц"
    )
    trials_today = serializers.ListField(
        child=TrialTodaySerializer(),
        help_text="Пробные занятия на сегодня"
    )
    trials_this_week = serializers.ListField(
        child=TrialWeekSerializer(),
        help_text="Пробные занятия на неделю"
    )


class ManagerTasksSerializer(serializers.Serializer):
    """Задачи на день для менеджера"""
    calls_to_make = serializers.ListField(
        child=CallToMakeSerializer(),
        help_text="Список студентов для обзвона"
    )
    meetings_today = serializers.ListField(
        child=MeetingTodaySerializer(),
        help_text="Встречи на сегодня"
    )
    pending_applications = serializers.IntegerField(
        help_text="Необработанные заявки"
    )


# ==================== MENTOR DASHBOARD SERIALIZERS ====================

class MentorGroupsStatsSerializer(serializers.Serializer):
    """Статистика групп для ментора"""
    my_groups = serializers.ListField(
        child=MyGroupSerializer(),
        help_text="Мои активные группы"
    )
    my_groups_count = serializers.IntegerField(help_text="Количество групп")
    total_students = serializers.IntegerField(help_text="Всего студентов")


class MentorScheduleStatsSerializer(serializers.Serializer):
    """Расписание для ментора"""
    schedule_today = serializers.ListField(
        child=ScheduleTodaySerializer(),
        help_text="Занятия на сегодня"
    )
    schedule_this_week = serializers.ListField(
        child=ScheduleWeekSerializer(),
        help_text="Занятия на неделю"
    )
    schedule_next_week = serializers.ListField(
        child=ScheduleWeekSerializer(),
        help_text="Занятия на следующую неделю"
    )


class MentorAttendanceStatsSerializer(serializers.Serializer):
    """Посещаемость для ментора"""
    group_attendance = serializers.ListField(
        child=GroupAttendanceItemSerializer(),
        help_text="Посещаемость по каждой группе за месяц"
    )
    absent_students = serializers.ListField(
        child=AbsentStudentSerializer(),
        help_text="Студенты, которые часто отсутствуют"
    )
    late_students = serializers.ListField(
        child=LateStudentSerializer(),
        help_text="Студенты, которые часто опаздывают"
    )
    student_attendance_history = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField()),
        help_text="История посещаемости по студенту"
    )


class MentorTeachingStatsSerializer(serializers.Serializer):
    """Учебный процесс для ментора"""
    lessons_conducted = serializers.IntegerField(help_text="Проведённые занятия (количество)")
    teaching_hours = serializers.IntegerField(help_text="Часы преподавания")
    students_finishing_soon = serializers.ListField(
        child=StudentFinishingSoonSerializer(),
        help_text="Студенты, которые скоро заканчивают"
    )
    students_falling_behind = serializers.ListField(
        child=StudentFallingBehindSerializer(),
        help_text="Студенты, которые отстают по посещаемости"
    )


class MentorIndividualStatsSerializer(serializers.Serializer):
    """Индивидуальные занятия для ментора"""
    individual_students = serializers.ListField(
        child=IndividualStudentSerializer(),
        help_text="Мои индивидуальные студенты"
    )
    individual_invoices = serializers.ListField(
        child=IndividualInvoiceSerializer(),
        help_text="Счета по индивидуальным занятиям"
    )
    individual_schedule = serializers.ListField(
        child=ScheduleWeekSerializer(),
        help_text="Расписание индивидуальных занятий"
    )


class StudentNoteSerializer(serializers.Serializer):
    """Заметка по студенту"""
    id = serializers.CharField()
    text = serializers.CharField()
    created_at = serializers.DateTimeField()
    created_by = serializers.CharField()


class DeletedRecordSerializer(serializers.Serializer):
    """Удалённая запись"""
    id = serializers.CharField()
    model = serializers.CharField()
    deleted_at = serializers.DateTimeField()
    deleted_by = serializers.CharField()


class MentorStudentDetailsSerializer(serializers.Serializer):
    """Детали студентов для ментора"""
    student_contacts = serializers.ListField(
        child=StudentContactSerializer(),
        help_text="Контакты студентов (телефон, родитель)"
    )
    enrollment_statuses = serializers.ListField(
        child=EnrollmentStatusItemSerializer(),
        help_text="Статусы зачислений"
    )
    financial_statuses = serializers.ListField(
        child=FinancialStatusItemSerializer(),
        help_text="Финансовый статус (оплачено ли)"
    )
    student_notes = serializers.ListField(
        child=StudentNoteSerializer(),
        help_text="Заметки по студентам"
    )


# ==================== ADMIN DASHBOARD SERIALIZERS ====================

class AdminSystemActivitySerializer(serializers.Serializer):
    """Системная активность для администратора"""
    logs_today = serializers.IntegerField(help_text="Записей в логах за сегодня")
    logs_this_week = serializers.IntegerField(help_text="Записей в логах за неделю")
    logs_by_action = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="Логи по типам действий (enrollment_created, payment_accepted...)"
    )
    deleted_records = serializers.ListField(
        child=DeletedRecordSerializer(),
        help_text="Удалённые/изменённые записи"
    )


class AdminUserActivitySerializer(serializers.Serializer):
    """Активность пользователей для администратора"""
    active_users = serializers.ListField(
        child=ActiveUserSerializer(),
        help_text="Активные пользователи (кто онлайн/заходил сегодня)"
    )
    users_by_role = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="Пользователи по ролям"
    )
    new_users_this_week = serializers.ListField(
        child=NewUserSerializer(),
        help_text="Новые пользователи"
    )
    last_login_by_user = serializers.ListField(
        child=LastLoginUserSerializer(),
        help_text="Последний вход по пользователям"
    )


class AdminOperationsControlSerializer(serializers.Serializer):
    """Контроль операций для администратора"""
    pending_payment_cancellations = serializers.ListField(
        child=PendingCancellationSerializer(),
        help_text="Запросы на аннулирование платежей (требуют подтверждения)"
    )
    cancelled_invoices = serializers.ListField(
        child=CancelledInvoiceItemSerializer(),
        help_text="Отменённые счета"
    )
    cancelled_payments = serializers.ListField(
        child=CancelledPaymentItemSerializer(),
        help_text="Отменённые платежи"
    )
    status_changes = serializers.ListField(
        child=StatusChangeLogSerializer(),
        help_text="Изменения статусов зачислений"
    )


class AdminUsersStatsSerializer(serializers.Serializer):
    """Пользователи для администратора"""
    users_list = serializers.ListField(
        child=UserListItemSerializer(),
        help_text="Список пользователей системы (по ролям)"
    )
    user_activity = serializers.ListField(
        child=UserActivityItemSerializer(),
        help_text="Активность пользователей (кто когда заходил)"
    )


# ==================== COMMON SERIALIZERS ====================

class DateRangeSerializer(serializers.Serializer):
    """Диапазон дат для статистики"""
    date_from = serializers.DateField(required=True, help_text="Дата от")
    date_to = serializers.DateField(required=True, help_text="Дата до")
    period = serializers.ChoiceField(
        choices=[
            ('today', 'Сегодня'),
            ('week', 'Неделя'),
            ('month', 'Месяц'),
            ('quarter', 'Квартал'),
            ('year', 'Год')
        ],
        required=False,
        help_text="Предустановленный период"
    )


class ChartDataPointSerializer(serializers.Serializer):
    """Точка данных для графика"""
    label = serializers.CharField()
    value = serializers.DecimalField(max_digits=12, decimal_places=2)
    date = serializers.DateField(allow_null=True)


class ChartDataSerializer(serializers.Serializer):
    """Данные для графика"""
    labels = serializers.ListField(child=serializers.CharField())
    values = serializers.ListField(child=serializers.DecimalField(max_digits=12, decimal_places=2))
    dates = serializers.ListField(child=serializers.DateField(allow_null=True))
