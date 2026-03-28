"""
Обновить period_month для существующих ежемесячных счетов.

Использование:
    python manage.py update_period_month
"""

from django.core.management.base import BaseCommand
from finance.models import Invoice


class Command(BaseCommand):
    help = 'Заполнить period_month для существующих ежемесячных счетов'

    def handle(self, *args, **options):
        self.stdout.write('🔄 Обновление period_month для ежемесячных счетов...\n')

        invoices = Invoice.objects.filter(type=Invoice.Type.MONTHLY)
        count = 0

        for invoice in invoices:
            if not invoice.period_month:
                invoice.period_month = invoice.period_start.strftime('%Y-%m')
                invoice.save(update_fields=['period_month'])
                count += 1

        self.stdout.write(self.style.SUCCESS(f'✅ Обновлено {count} счетов'))

        # Показать примеры
        self.stdout.write('\n📋 Примеры:')
        for inv in Invoice.objects.filter(type=Invoice.Type.MONTHLY).order_by('-created_at')[:5]:
            self.stdout.write(f'  • {inv.period_month} ({inv.period_month_display}) | {inv.student} | {inv.amount} сом')
