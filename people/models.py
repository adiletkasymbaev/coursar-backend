import uuid
from django.db import models
from django.db.models import Sum
from accounts.models import User

class Student(models.Model):
    class Source(models.TextChoices):
        INSTAGRAM      = 'instagram',      'Instagram'
        RECOMMENDATION = 'recommendation', 'Рекомендация'
        SIGNAGE        = 'signage',        'Вывеска'
        WEBSITE        = 'website',        'Сайт'
        OTHER          = 'other',          'Другое'

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4)
    last_name    = models.CharField(max_length=100)
    first_name   = models.CharField(max_length=100)
    middle_name  = models.CharField(max_length=100, blank=True)
    phone        = models.CharField(max_length=30)
    parent_phone = models.CharField(max_length=30, blank=True)
    birth_date   = models.DateField(null=True, blank=True)
    source       = models.CharField(max_length=20, choices=Source.choices, blank=True)
    comment      = models.TextField(blank=True)
    generated_password = models.CharField(max_length=128, blank=True, default='',
                                           help_text='Сгенерированный пароль')
    created_at   = models.DateTimeField(auto_now_add=True)
    created_by   = models.ForeignKey(User, on_delete=models.PROTECT,
                                     related_name='created_students')

    @property
    def age(self):
        from datetime import date
        today = date.today()
        b = self.birth_date
        return today.year - b.year - ((today.month, today.day) < (b.month, b.day))

    def get_financial_stats(self):
        """
        Возвращает полную финансовую статистику по всем активным зачислениям студента.
        """
        from datetime import date
        from finance.models import Invoice, Payment
        from groups.models import Enrollment

        # Активные зачисления
        active_enrollments = self.enrollments.filter(
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        )

        total_invoiced = 0
        total_paid = 0
        all_overdue_invoices = []

        for enrollment in active_enrollments:
            invoices_qs = enrollment.invoices.filter(is_cancelled=False)
            total_invoiced += invoices_qs.aggregate(total=Sum('amount'))['total'] or 0

            invoice_ids = invoices_qs.values_list('id', flat=True)
            paid = Payment.objects.filter(
                invoice_id__in=invoice_ids,
                cancellation_status=Payment.CancellationStatus.NONE
            ).aggregate(total=Sum('amount'))['total'] or 0
            total_paid += paid

            # Собираем просроченные счета
            for inv in invoices_qs:
                if inv.status == 'overdue':
                    all_overdue_invoices.append(inv)

        all_overdue_invoices.sort(key=lambda x: x.due_date)

        is_overdue = len(all_overdue_invoices) > 0
        overdue_since = all_overdue_invoices[0].due_date if is_overdue else None
        overdue_days = (date.today() - overdue_since).days if is_overdue else 0
        overdue_amount = sum(inv.remaining for inv in all_overdue_invoices)

        # Общая сумма к оплате (по всем неоплаченным счетам)
        total_pending = 0
        for enrollment in active_enrollments:
            for inv in enrollment.invoices.filter(is_cancelled=False):
                if inv.status in ['pending', 'partial']:
                    total_pending += inv.remaining

        return {
            'total_invoiced': total_invoiced,
            'total_paid': total_paid,
            'balance': total_invoiced - total_paid,
            'is_overdue': is_overdue,
            'overdue_since': overdue_since,
            'overdue_days': overdue_days,
            'overdue_amount': overdue_amount,
            'total_pending': total_pending,
            'overdue_invoices_count': len(all_overdue_invoices),
            'active_enrollments_count': active_enrollments.count(),
        }

    @property
    def total_invoiced(self):
        """Общая сумма счетов по активным зачислениям"""
        return self.get_financial_stats()['total_invoiced']

    @property
    def total_paid(self):
        """Общая сумма оплат по активным зачислениям"""
        return self.get_financial_stats()['total_paid']

    @property
    def balance(self):
        """Баланс студента (положительный = должен)"""
        return self.get_financial_stats()['balance']

    @property
    def is_overdue(self):
        """Есть ли просрочка"""
        return self.get_financial_stats()['is_overdue']

    @property
    def overdue_days(self):
        """Сколько дней длится самая ранняя просрочка"""
        return self.get_financial_stats()['overdue_days']

    @property
    def overdue_amount(self):
        """Сумма задолженности по просроченным счетам"""
        return self.get_financial_stats()['overdue_amount']

    def __str__(self):
        return f"{self.last_name} {self.first_name}"


class Mentor(models.Model):
    id               = models.UUIDField(primary_key=True, default=uuid.uuid4)
    full_name        = models.CharField(max_length=200)
    phone            = models.CharField(max_length=30)
    specializations  = models.JSONField(
        default=list,
        blank=True,
        help_text='Список специализаций (например, ["Python", "Django"])'
    )
    is_active        = models.BooleanField(default=True)
    generated_password = models.CharField(max_length=128, blank=True, default='',
                                          help_text='Сгенерированный пароль (хранится в открытом виде для директора)')

    def __str__(self):
        return self.full_name