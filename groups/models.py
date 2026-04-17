import uuid
from datetime import datetime
from django.db import models
from django.db.models import Sum
from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room


class Group(models.Model):
    class Status(models.TextChoices):
        RECRUITING = 'recruiting', 'Набор'
        ACTIVE     = 'active',     'Активна'
        FINISHED   = 'finished',   'Завершена'
        CANCELLED  = 'cancelled',  'Отменена'

    class GroupType(models.TextChoices):
        REGULAR    = 'regular', 'Постоянная группа'
        INDIVIDUAL = 'individual', 'Индивидуальная группа'

    id             = models.UUIDField(primary_key=True, default=uuid.uuid4)
    course         = models.ForeignKey(Course, on_delete=models.PROTECT)
    mentor         = models.ForeignKey(Mentor, on_delete=models.PROTECT)
    room           = models.ForeignKey(Room, on_delete=models.PROTECT)
    name           = models.CharField(max_length=200)
    group_type     = models.CharField(max_length=20, choices=GroupType.choices,
                                      default=GroupType.REGULAR)
    default_price  = models.PositiveIntegerField(null=True, blank=True)
    max_students   = models.PositiveSmallIntegerField()
    # Для постоянных групп: [{"day": "monday", "time": "18:00"}, ...]
    # Для индивидуальных: хранит текущее расписание или пустой список
    schedule       = models.JSONField(default=list)
    started_at     = models.DateField()
    prep_lesson_at = models.DateField(null=True, blank=True)
    ended_at       = models.DateField(null=True, blank=True)
    status         = models.CharField(max_length=20, choices=Status.choices,
                                      default=Status.RECRUITING)
    created_at     = models.DateTimeField(auto_now_add=True)

    @property
    def active_students_count(self):
        return self.enrollments.filter(status=Enrollment.Status.ACTIVE).count()

    def __str__(self):
        return self.name


class Schedule(models.Model):
    """
    Модель для хранения графика занятий группы.
    Определяет в какие дни недели и во сколько проходят занятия.
    """
    
    class DayOfWeek(models.TextChoices):
        MONDAY    = 'monday', 'Понедельник'
        TUESDAY   = 'tuesday', 'Вторник'
        WEDNESDAY = 'wednesday', 'Среда'
        THURSDAY  = 'thursday', 'Четверг'
        FRIDAY    = 'friday', 'Пятница'
        SATURDAY  = 'saturday', 'Суббота'
        SUNDAY    = 'sunday', 'Воскресенье'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='schedules')
    
    # День недели
    day_of_week = models.CharField(max_length=10, choices=DayOfWeek.choices)
    
    # Время занятия
    start_time = models.TimeField()
    end_time = models.TimeField()
    
    # Опционально: дата окончания действия этого расписания
    # Если null — расписание действует бессрочно
    valid_until = models.DateField(null=True, blank=True)
    
    # Опционально: комната (если отличается от основной у группы)
    room = models.ForeignKey(Room, on_delete=models.PROTECT, null=True, blank=True)
    
    # Комментарий (опционально)
    note = models.TextField(blank=True)
    
    # Активность
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['day_of_week', 'start_time']
        indexes = [
            models.Index(fields=['group', 'is_active']),
            models.Index(fields=['day_of_week']),
        ]

    @property
    def duration_minutes(self):
        """Длительность занятия в минутах"""
        from datetime import datetime
        start = datetime.combine(datetime.today().date(), self.start_time)
        end = datetime.combine(datetime.today().date(), self.end_time)
        return int((end - start).total_seconds() / 60)

    @property
    def is_valid(self):
        """Действует ли ещё это расписание"""
        from datetime import date
        if self.valid_until is None:
            return True
        return self.valid_until >= date.today()

    def __str__(self):
        day_label = self.get_day_of_week_display()
        return f"{self.group.name} | {day_label} {self.start_time}-{self.end_time}"

    def clean(self):
        """Валидация данных"""
        from django.core.exceptions import ValidationError
        
        if self.start_time >= self.end_time:
            raise ValidationError({'end_time': 'Время окончания должно быть позже времени начала'})


class Enrollment(models.Model):
    class Status(models.TextChoices):
        ACTIVE      = 'active',      'Активен'
        FROZEN      = 'frozen',      'Заморозка'
        COMPLETED   = 'completed',   'Завершил'
        EXPELLED    = 'expelled',    'Отчислен'
        TRANSFERRED = 'transferred', 'Перевёлся'

    class ExitReason(models.TextChoices):
        FINANCIAL   = 'financial',   'Финансово'
        DISLIKED    = 'disliked',    'Не понравилось'
        COMPLETED   = 'completed',   'Окончил курс'
        RELOCATED   = 'relocated',   'Переехал'
        TRANSFERRED = 'transferred', 'Перевёлся'
        OTHER       = 'other',       'Другое'

    class ContractStatus(models.TextChoices):
        NONE     = 'none',     'Нет договора'
        SIGNED   = 'signed',   'Подписан'
        TAKEN    = 'taken',    'Забрал оригинал'
        PENDING  = 'pending',  'Ожидает подписи'

    id                = models.UUIDField(primary_key=True, default=uuid.uuid4)
    student           = models.ForeignKey(Student, on_delete=models.PROTECT,
                                          related_name='enrollments')
    group             = models.ForeignKey(Group, on_delete=models.PROTECT,
                                          related_name='enrollments')
    custom_price      = models.PositiveIntegerField(null=True, blank=True)
    # Фиксированная цена на момент зачисления (не меняется задним числом)
    locked_price      = models.PositiveIntegerField(null=True, blank=True,
                                                       help_text="Цена на момент зачисления")
    status            = models.CharField(max_length=20, choices=Status.choices,
                                         default=Status.ACTIVE)
    enrolled_at       = models.DateField()
    exited_at         = models.DateField(null=True, blank=True)
    exit_reason       = models.CharField(max_length=20, choices=ExitReason.choices,
                                         blank=True)
    exit_comment      = models.TextField(blank=True)
    freeze_until      = models.DateField(null=True, blank=True)
    transferred_to    = models.OneToOneField('self', null=True, blank=True,
                                             on_delete=models.SET_NULL,
                                             related_name='transferred_from')
    created_by        = models.ForeignKey(User, on_delete=models.PROTECT)

    contract_status = models.CharField(
        max_length=20,
        choices=ContractStatus.choices,
        default=ContractStatus.NONE
    )
    contract_signed_at = models.DateField(null=True, blank=True)

    @property
    def effective_price(self):
        """
        Каскадный приоритет тарифа.
        1. custom_price — ручная цена менеджера
        2. group.default_price — текущая цена группы
        3. locked_price — зафиксированная авто-цена на момент зачисления
           (используется если group.default_price изменён/удалён)
        4. course.default_price — текущая цена курса
        """
        return (self.custom_price
                or self.group.default_price
                or self.locked_price
                or self.group.course.default_price)

    # ==================== ФИНАНСОВЫЕ МЕТОДЫ ====================

    def get_financial_stats(self):
        """
        Возвращает полную финансовую статистику по зачислению.
        Используется для API и внутренних расчётов.
        """
        from datetime import date
        from finance.models import Invoice, Payment

        invoices_qs = self.invoices.filter(is_cancelled=False)
        total_invoiced = invoices_qs.aggregate(total=Sum('amount'))['total'] or 0

        # Сумма оплат по счетам этого зачисления
        invoice_ids = invoices_qs.values_list('id', flat=True)
        total_paid = Payment.objects.filter(
            invoice_id__in=invoice_ids,
            cancellation_status=Payment.CancellationStatus.NONE
        ).aggregate(total=Sum('amount'))['total'] or 0

        # Все просроченные счета (дедлайн прошёл и есть остаток)
        overdue_invoices = [
            inv for inv in invoices_qs
            if inv.status == 'overdue'
        ]
        overdue_invoices.sort(key=lambda x: x.due_date)

        is_overdue = len(overdue_invoices) > 0
        overdue_since = overdue_invoices[0].due_date if is_overdue else None
        overdue_days = (date.today() - overdue_since).days if is_overdue else 0
        overdue_amount = sum(inv.remaining for inv in overdue_invoices)

        # Все неоплаченные счета (включая будущие)
        pending_invoices = [
            inv for inv in invoices_qs
            if inv.status in ['pending', 'partial'] and not inv.is_cancelled
        ]
        total_pending = sum(inv.remaining for inv in pending_invoices)

        return {
            'total_invoiced': total_invoiced,
            'total_paid': total_paid,
            'balance': total_invoiced - total_paid,
            'is_overdue': is_overdue,
            'overdue_since': overdue_since,
            'overdue_days': overdue_days,
            'overdue_amount': overdue_amount,
            'total_pending': total_pending,
            'overdue_invoices_count': len(overdue_invoices),
        }

    @property
    def total_invoiced(self):
        """Общая сумма всех счетов по зачислению"""
        return self.get_financial_stats()['total_invoiced']

    @property
    def total_paid(self):
        """Общая сумма оплат по счетам зачисления"""
        return self.get_financial_stats()['total_paid']

    @property
    def balance(self):
        """Баланс (положительный = должен студент)"""
        return self.get_financial_stats()['balance']

    @property
    def is_overdue(self):
        """Есть ли просрочка"""
        return self.get_financial_stats()['is_overdue']

    @property
    def overdue_since(self):
        """Дата начала самой ранней просрочки"""
        return self.get_financial_stats()['overdue_since']

    @property
    def overdue_days(self):
        """Сколько дней длится просрочка (0 если нет просрочки)"""
        return self.get_financial_stats()['overdue_days']

    @property
    def overdue_amount(self):
        """Сумма задолженности по просроченным счетам"""
        return self.get_financial_stats()['overdue_amount']

    @property
    def total_pending(self):
        """Общая сумма к оплате (по всем активным счетам)"""
        return self.get_financial_stats()['total_pending']

    def __str__(self):
        return f"{self.student} → {self.group}"