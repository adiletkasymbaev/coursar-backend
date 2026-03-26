import uuid
from django.db import models
from django.db.models import Sum
from accounts.models import User
from people.models import Student
from groups.models import Enrollment

class Invoice(models.Model):
    class Type(models.TextChoices):
        MONTHLY    = 'monthly',    'Ежемесячный'
        INDIVIDUAL = 'individual', 'Индивидуальное занятие'
        MANUAL     = 'manual',     'Ручной'

    mentor = models.ForeignKey(
       'people.Mentor',
        null=True, blank=True,
        on_delete=models.PROTECT,
        related_name='individual_invoices'
    )

    id                = models.UUIDField(primary_key=True, default=uuid.uuid4)
    enrollment        = models.ForeignKey(Enrollment, null=True, blank=True,
                                     on_delete=models.PROTECT,
                                     related_name='invoices')
    student           = models.ForeignKey(Student, on_delete=models.PROTECT,
                                     related_name='invoices')
    type              = models.CharField(max_length=20, choices=Type.choices)
    amount            = models.PositiveIntegerField()
    period_start      = models.DateField()
    period_end        = models.DateField()
    due_date          = models.DateField()
    note              = models.TextField(blank=True)
    created_by        = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at        = models.DateTimeField(auto_now_add=True)
    is_cancelled      = models.BooleanField(default=False)
    cancelled_at      = models.DateTimeField(null=True, blank=True)
    cancelled_by      = models.ForeignKey(User, null=True, blank=True,
                                        on_delete=models.PROTECT,
                                        related_name='cancelled_invoices')
    cancellation_note = models.TextField(blank=True)

    @property
    def paid_amount(self):
        result = self.payments.filter(
            cancellation_status=Payment.CancellationStatus.NONE
        ).aggregate(total=Sum('amount'))['total']
        return result or 0

    @property
    def remaining(self):
        return self.amount - self.paid_amount

    @property
    def status(self):
        from datetime import date

        if self.is_cancelled:
            return 'cancelled'

        paid = self.paid_amount
        if paid >= self.amount:
            return 'closed'
        if paid == 0 and self.due_date < date.today():
            return 'overdue'
        if paid > 0:
            return 'partial'
        return 'pending'

    @property
    def overdue_days(self):
        """
        Количество дней просрочки.
        Возвращает 0, если счёт не просрочен.
        """
        from datetime import date

        if self.is_cancelled:
            return 0
        
        if self.status not in ['overdue', 'partial']:
            return 0
        
        if self.due_date >= date.today():
            return 0
        
        return (date.today() - self.due_date).days

    def __str__(self):
        return f"Invoice {self.student} | {self.period_start} | {self.amount} сом"


class Payment(models.Model):
    class CancellationStatus(models.TextChoices):
        NONE      = 'none',      'Нет'
        REQUESTED = 'requested', 'Запрошено'
        CONFIRMED = 'confirmed', 'Аннулирован'

    cancellation_status = models.CharField(
        max_length=20,
        choices=CancellationStatus.choices,
        default=CancellationStatus.NONE
    )
    cancellation_note      = models.TextField(blank=True)
    cancellation_requested_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.PROTECT,
        related_name='cancellation_requests'
    )
    cancelled_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.PROTECT,
        related_name='cancelled_payments'
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4)
    invoice     = models.ForeignKey(Invoice, on_delete=models.PROTECT,
                                    related_name='payments')
    student     = models.ForeignKey(Student, on_delete=models.PROTECT,
                                    related_name='payments')
    amount      = models.PositiveIntegerField()
    paid_at     = models.DateField()
    accepted_by = models.ForeignKey(User, on_delete=models.PROTECT,
                                    related_name='accepted_payments')
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment {self.student} | {self.amount} сом | {self.paid_at}"
    
    @property
    def paid_amount(self):
        result = self.payments.exclude(
            cancellation_status=Payment.CancellationStatus.CONFIRMED
        ).aggregate(total=Sum('amount'))['total']
        return result or 0
    
class Expense(models.Model):
    class Category(models.TextChoices):
        SALARY       = 'salary',       'Зарплата'
        RENT         = 'rent',         'Аренда'
        UTILITY      = 'utility',      'Коммунальные'
        SUPPLY       = 'supply',       'Расходники'
        MARKETING    = 'marketing',    'Маркетинг и реклама'
        EQUIPMENT    = 'equipment',    'Оборудование'
        SOFTWARE     = 'software',     'ПО и сервисы'
        TRAINING     = 'training',     'Обучение сотрудников'
        TRANSPORT    = 'transport',    'Транспортные расходы'
        FOOD         = 'food',         'Питание'
        MAINTENANCE  = 'maintenance',  'Техническое обслуживание'
        TAXES        = 'taxes',        'Налоги и сборы'
        BOOKS        = 'books',        'Учебные материалы и книги'
        OTHER        = 'other',        'Другое'

    id          = models.UUIDField(primary_key=True, default=uuid.uuid4)
    category    = models.CharField(max_length=20, choices=Category.choices)
    amount      = models.PositiveIntegerField()
    description = models.TextField(blank=True)
    expense_date = models.DateField()
    created_by  = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Расход'
        verbose_name_plural = 'Расходы'
        ordering = ['-expense_date']

    def __str__(self):
        return f"{self.get_category_display()}: {self.amount} сом | {self.expense_date}"


class Income(models.Model):
    """
    Модель для учёта прочих доходов (не от оплаты обучения).
    Включая продажу книг, учебных материалов и т.д.
    """
    class Type(models.TextChoices):
        BOOK_SALE       = 'book_sale',       'Продажа книг'
        MATERIAL_SALE   = 'material_sale',   'Продажа материалов'
        INDIVIDUAL_CONSULTATION = 'individual_consultation', 'Индивидуальная консультация'
        CORPORATE_TRAINING = 'corporate_training', 'Корпоративное обучение'
        DONATION        = 'donation',        'Пожертвование'
        REFUND          = 'refund',          'Возврат (отмена расхода)'
        OTHER           = 'other',           'Другое'

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4)
    type         = models.CharField(max_length=30, choices=Type.choices)
    amount       = models.PositiveIntegerField()
    description  = models.TextField(blank=True)
    income_date  = models.DateField()
    student      = models.ForeignKey(
        Student, 
        on_delete=models.PROTECT, 
        null=True, 
        blank=True,
        related_name='other_incomes',
        help_text='Опционально: если доход связан со студентом'
    )
    created_by   = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Доход'
        verbose_name_plural = 'Доходы'
        ordering = ['-income_date']

    def __str__(self):
        return f"{self.get_type_display()}: {self.amount} сом | {self.income_date}"