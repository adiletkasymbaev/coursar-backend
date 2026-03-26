from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.db.models import Sum
from .models import Invoice, Payment, Expense, Income


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ['amount', 'paid_at', 'accepted_by', 'cancellation_status']
    readonly_fields = ['amount', 'paid_at', 'accepted_by', 'cancellation_status']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'student_name', 'amount', 'paid_amount_display', 'due_date']
    list_filter = ['type', 'is_cancelled', 'due_date', 'created_at']
    search_fields = [
        'student__last_name', 'student__first_name',
        'student__phone', 'enrollment__group__name'
    ]
    ordering = ['-created_at']
    readonly_fields = [
        'id', 'paid_amount_display', 'remaining_display', 'get_status',
        'created_at', 'created_by', 'cancelled_at', 'cancelled_by'
    ]
    inlines = [PaymentInline]
    
    fieldsets = (
        (None, {
            'fields': (
                'id', 'enrollment', 'student', 'type',
                'amount', 'period_start', 'period_end', 'due_date'
            )
        }),
        (_('Дополнительно'), {
            'fields': ('note',)
        }),
        (_('Статус оплаты'), {
            'fields': ('paid_amount_display', 'remaining_display', 'get_status'),
            'description': 'Автоматически рассчитанные поля'
        }),
        (_('Отмена'), {
            'fields': ('is_cancelled', 'cancelled_at', 'cancelled_by', 'cancellation_note'),
            'classes': ('collapse',)
        }),
        (_('Служебная информация'), {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def invoice_number(self, obj):
        return str(obj.id)[:8]
    invoice_number.short_description = '№'
    
    def student_name(self, obj):
        return str(obj.student)
    student_name.short_description = 'Студент'
    student_name.admin_order_field = 'student__last_name'
    
    def paid_amount_display(self, obj):
        return obj.paid_amount
    paid_amount_display.short_description = 'Оплачено'
    
    def remaining_display(self, obj):
        return obj.remaining
    remaining_display.short_description = 'Остаток'
    
    def get_status(self, obj):
        return obj.status
    get_status.short_description = 'Статус'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'student', 'enrollment', 'enrollment__group', 'created_by'
        )
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['payment_number', 'student_name', 'amount', 'paid_at']
    list_filter = ['cancellation_status', 'paid_at', 'created_at']
    search_fields = [
        'student__last_name', 'student__first_name',
        'student__phone', 'invoice__id'
    ]
    ordering = ['-paid_at']
    readonly_fields = [
        'id', 'created_at', 'accepted_by',
        'cancelled_at', 'cancelled_by', 'cancellation_requested_by'
    ]
    
    fieldsets = (
        (None, {
            'fields': ('id', 'invoice', 'student', 'amount', 'paid_at')
        }),
        (_('Статус отмены'), {
            'fields': (
                'cancellation_status', 'cancellation_note',
                'cancellation_requested_by', 'cancelled_by', 'cancelled_at'
            ),
            'classes': ('collapse',)
        }),
        (_('Служебная информация'), {
            'fields': ('accepted_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def payment_number(self, obj):
        return str(obj.id)[:8]
    payment_number.short_description = '№'
    
    def student_name(self, obj):
        return str(obj.student)
    student_name.short_description = 'Студент'
    student_name.admin_order_field = 'student__last_name'
    
    def invoice_number(self, obj):
        return str(obj.invoice.id)[:8] if obj.invoice else '-'
    invoice_number.short_description = 'Счёт'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'student', 'invoice', 'accepted_by'
        )


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['category', 'amount', 'expense_date', 'created_by_name', 'created_at']
    list_filter = ['category', 'expense_date', 'created_at']
    search_fields = ['description', 'category']
    ordering = ['-expense_date']
    readonly_fields = ['created_at', 'created_by']

    fieldsets = (
        (None, {
            'fields': ('category', 'amount', 'expense_date', 'description')
        }),
        (_('Служебная информация'), {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def created_by_name(self, obj):
        return obj.created_by.get_full_name()
    created_by_name.short_description = 'Создал'


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ['type', 'amount', 'income_date', 'student_name', 'created_by_name', 'created_at']
    list_filter = ['type', 'income_date', 'created_at']
    search_fields = ['description', 'student__last_name', 'student__first_name']
    ordering = ['-income_date']
    readonly_fields = ['created_at', 'created_by']

    fieldsets = (
        (None, {
            'fields': ('type', 'amount', 'income_date', 'description', 'student')
        }),
        (_('Служебная информация'), {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def student_name(self, obj):
        return obj.student.get_full_name() if obj.student else '-'
    student_name.short_description = 'Студент'

    def created_by_name(self, obj):
        return obj.created_by.get_full_name()
    created_by_name.short_description = 'Создал'
