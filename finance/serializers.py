from rest_framework import serializers
from django.utils.timezone import now
from finance.models import Invoice, Payment, Expense, Income
from people.models import Student
from groups.models import Enrollment, Group
from accounts.models import User


# ==================== INVOICE SERIALIZERS ====================

class StudentShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор студента"""
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ['id', 'full_name', 'phone']
        read_only_fields = fields

    def get_full_name(self, obj) -> str:
        return f"{obj.last_name} {obj.first_name}"


class EnrollmentShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор зачисления"""
    student = StudentShortSerializer(read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)

    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'group_name', 'status']
        read_only_fields = fields


class InvoiceListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка счетов"""
    student = StudentShortSerializer(read_only=True)
    enrollment_id = serializers.UUIDField(source='enrollment.id', read_only=True, allow_null=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    status = serializers.CharField(read_only=True)
    paid_amount = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    remaining = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    overdue_days = serializers.IntegerField(read_only=True, help_text="Дней просрочки")
    period_month = serializers.CharField(read_only=True, help_text="Период счёта (YYYY-MM)")
    period_month_display = serializers.CharField(read_only=True, help_text="Период счёта (Март 2024)")

    class Meta:
        model = Invoice
        fields = [
            'id', 'enrollment_id', 'student', 'type', 'type_display',
            'amount', 'paid_amount', 'remaining', 'status',
            'period_start', 'period_end', 'due_date', 'period_month', 'period_month_display',
            'is_cancelled', 'created_by_name', 'created_at', 'overdue_days'
        ]
        read_only_fields = fields


class InvoiceCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания счёта"""
    student_id = serializers.UUIDField(write_only=True)
    enrollment_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    period_month = serializers.CharField(
        required=False, 
        allow_blank=True,
        help_text="Период счёта в формате YYYY-MM (например, 2024-03). Заполняется автоматически если не указан."
    )

    class Meta:
        model = Invoice
        fields = [
            'id', 'enrollment_id', 'student_id', 'type',
            'amount', 'period_start', 'period_end', 'due_date', 'note', 'period_month'
        ]

    def validate(self, attrs):
        student_id = attrs.get('student_id')
        enrollment_id = attrs.get('enrollment_id')
        type_ = attrs.get('type')
        period_start = attrs.get('period_start')
        period_end = attrs.get('period_end')
        due_date = attrs.get('due_date')

        # Проверка студента
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            raise serializers.ValidationError({'student_id': 'Студент не найден'})

        # Проверка enrollment
        enrollment = None
        if enrollment_id:
            try:
                enrollment = Enrollment.objects.get(id=enrollment_id, student=student)
            except Enrollment.DoesNotExist:
                raise serializers.ValidationError({
                    'enrollment_id': 'Зачисление не найдено для данного студента'
                })
        else:
            # Для типа 'monthly' enrollment обязателен
            if type_ == Invoice.Type.MONTHLY:
                raise serializers.ValidationError({
                    'enrollment_id': 'Для ежемесячного счёта enrollment обязателен'
                })

        # Проверка дат
        if period_start >= period_end:
            raise serializers.ValidationError({
                'period_start': 'Дата начала должна быть раньше даты окончания'
            })
        if due_date < period_start:
            raise serializers.ValidationError({
                'due_date': 'Дата оплаты должна быть после даты начала периода'
            })

        # Валидация period_month если указан
        period_month = attrs.get('period_month', '')
        if period_month:
            import re
            if not re.match(r'^\d{4}-\d{2}$', period_month):
                raise serializers.ValidationError({
                    'period_month': 'Период должен быть в формате YYYY-MM (например, 2024-03)'
                })

        attrs['student'] = student
        attrs['enrollment'] = enrollment
        attrs.pop('student_id', None)
        attrs.pop('enrollment_id', None)

        return attrs

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class InvoiceDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о счёте"""
    student = StudentShortSerializer(read_only=True)
    enrollment = EnrollmentShortSerializer(read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    status = serializers.CharField(read_only=True)
    paid_amount = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    remaining = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    payments_count = serializers.SerializerMethodField()
    overdue_days = serializers.IntegerField(read_only=True, help_text="Дней просрочки")
    period_month = serializers.CharField(read_only=True)
    period_month_display = serializers.CharField(read_only=True)

    class Meta:
        model = Invoice
        fields = [
            'id', 'enrollment', 'student', 'type', 'type_display',
            'amount', 'paid_amount', 'remaining', 'status',
            'period_start', 'period_end', 'due_date', 'period_month', 'period_month_display',
            'note', 'is_cancelled', 'cancelled_at', 'cancellation_note',
            'created_by_name', 'created_at', 'payments_count', 'overdue_days'
        ]
        read_only_fields = fields

    def get_payments_count(self, obj) -> int:
        return obj.payments.count()


class InvoiceUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления счёта"""
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    status = serializers.CharField(read_only=True)
    paid_amount = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    remaining = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)

    class Meta:
        model = Invoice
        fields = [
            'id', 'type', 'type_display', 'amount',
            'period_start', 'period_end', 'due_date', 'note',
            'status', 'paid_amount', 'remaining'
        ]
        read_only_fields = ['id', 'status', 'paid_amount', 'remaining']


# ==================== PAYMENT SERIALIZERS ====================

class PaymentListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка платежей"""
    student = StudentShortSerializer(read_only=True)
    invoice_id = serializers.UUIDField(source='invoice.id', read_only=True)
    accepted_by_name = serializers.CharField(source='accepted_by.get_full_name', read_only=True)
    cancellation_status_display = serializers.CharField(source='get_cancellation_status_display', read_only=True)
    note = serializers.CharField(read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice_id', 'student', 'amount', 'paid_at', 'note',
            'accepted_by_name', 'cancellation_status', 'cancellation_status_display',
            'created_at'
        ]
        read_only_fields = fields


class PaymentCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания платежа"""
    invoice_id = serializers.UUIDField(write_only=True)
    student_id = serializers.UUIDField(write_only=True)
    note = serializers.CharField(
        required=False, 
        allow_blank=True,
        help_text="Комментарий к платежу (например, 'наличные', 'перевод на карту')"
    )

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice_id', 'student_id', 'amount', 'paid_at', 'note'
        ]

    def validate(self, attrs):
        invoice_id = attrs.get('invoice_id')
        student_id = attrs.get('student_id')
        amount = attrs.get('amount')

        # Проверка счёта
        try:
            invoice = Invoice.objects.get(id=invoice_id)
        except Invoice.DoesNotExist:
            raise serializers.ValidationError({'invoice_id': 'Счёт не найден'})

        # Проверка студента
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            raise serializers.ValidationError({'student_id': 'Студент не найден'})

        # Проверка: платёж не должен превышать остаток
        if amount > invoice.remaining:
            raise serializers.ValidationError({
                'amount': f'Сумма платежа не может превышать остаток ({invoice.remaining} сом)'
            })

        # Проверка: счёт не должен быть отменён
        if invoice.is_cancelled:
            raise serializers.ValidationError({
                'invoice_id': 'Нельзя создать платёж для отменённого счёта'
            })

        attrs['invoice'] = invoice
        attrs['student'] = student
        attrs.pop('invoice_id', None)
        attrs.pop('student_id', None)

        return attrs

    def create(self, validated_data):
        validated_data['accepted_by'] = self.context['request'].user
        return super().create(validated_data)


class PaymentDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о платеже"""
    student = StudentShortSerializer(read_only=True)
    invoice_id = serializers.UUIDField(source='invoice.id', read_only=True)
    accepted_by_name = serializers.CharField(source='accepted_by.get_full_name', read_only=True)
    cancellation_status_display = serializers.CharField(source='get_cancellation_status_display', read_only=True)
    cancellation_requested_by_name = serializers.CharField(
        source='cancellation_requested_by.get_full_name', read_only=True, allow_null=True
    )
    cancelled_by_name = serializers.CharField(
        source='cancelled_by.get_full_name', read_only=True, allow_null=True
    )
    note = serializers.CharField(read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice_id', 'student', 'amount', 'paid_at', 'note',
            'accepted_by_name', 'created_at',
            'cancellation_status', 'cancellation_status_display',
            'cancellation_note', 'cancellation_requested_by_name',
            'cancelled_by_name', 'cancelled_at'
        ]
        read_only_fields = fields


# ==================== EXPENSE SERIALIZERS ====================

class ExpenseListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка расходов"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Expense
        fields = [
            'id', 'category', 'category_display', 'amount',
            'description', 'expense_date', 'created_by_name', 'created_at'
        ]
        read_only_fields = fields


class ExpenseCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания расхода"""

    class Meta:
        model = Expense
        fields = [
            'id', 'category', 'amount', 'description', 'expense_date'
        ]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Сумма расхода должна быть больше 0")
        return value

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class ExpenseDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о расходе"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Expense
        fields = [
            'id', 'category', 'category_display', 'amount',
            'description', 'expense_date', 'created_by_name', 'created_at'
        ]
        read_only_fields = fields


class ExpenseUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления расхода"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Expense
        fields = [
            'id', 'category', 'category_display', 'amount',
            'description', 'expense_date', 'created_by_name', 'created_at'
        ]
        read_only_fields = ['id', 'created_by_name', 'created_at']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Сумма расхода должна быть больше 0")
        return value


# ==================== INCOME SERIALIZERS ====================

class IncomeListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка доходов"""
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    student = StudentShortSerializer(read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Income
        fields = [
            'id', 'type', 'type_display', 'amount',
            'description', 'income_date', 'student',
            'created_by_name', 'created_at'
        ]
        read_only_fields = fields


class IncomeCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания дохода"""
    student_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Income
        fields = [
            'id', 'type', 'amount', 'description', 'income_date', 'student_id'
        ]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Сумма дохода должна быть больше 0")
        return value

    def validate(self, attrs):
        student_id = attrs.get('student_id')
        
        # Проверка студента
        if student_id:
            try:
                student = Student.objects.get(id=student_id)
                attrs['student'] = student
                attrs.pop('student_id', None)
            except Student.DoesNotExist:
                raise serializers.ValidationError({'student_id': 'Студент не найден'})
        
        return attrs

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class IncomeDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о доходе"""
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    student = StudentShortSerializer(read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Income
        fields = [
            'id', 'type', 'type_display', 'amount',
            'description', 'income_date', 'student',
            'created_by_name', 'created_at'
        ]
        read_only_fields = fields


class IncomeUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления дохода"""
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Income
        fields = [
            'id', 'type', 'type_display', 'amount',
            'description', 'income_date', 'student',
            'created_by_name', 'created_at'
        ]
        read_only_fields = ['id', 'created_by_name', 'created_at']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Сумма дохода должна быть больше 0")
        return value


# ==================== FINANCE STATS SERIALIZERS ====================

class FinanceStatsSerializer(serializers.Serializer):
    """Сериализатор для финансовой статистики"""
    total_invoices = serializers.IntegerField()
    total_invoice_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_remaining = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_expenses = serializers.DecimalField(max_digits=12, decimal_places=2)
    expenses_by_category = serializers.DictField(
        child=serializers.DecimalField(max_digits=12, decimal_places=2),
        help_text="Расходы по категориям (salary, rent, utility...)"
    )
    total_income = serializers.DecimalField(max_digits=12, decimal_places=2)
    incomes_by_type = serializers.DictField(
        child=serializers.DecimalField(max_digits=12, decimal_places=2),
        help_text="Доходы по типам (book_sale, consultation, donation...)"
    )
    net_profit = serializers.DecimalField(max_digits=12, decimal_places=2)
    overdue_invoices = serializers.IntegerField()
    overdue_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    # Метрики эффективности
    payment_rate = serializers.DecimalField(
        max_digits=6, decimal_places=2,
        help_text="Процент оплаты счетов (%)"
    )
    average_check = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Средний чек (сумма платежа)"
    )
    avg_overdue_days = serializers.IntegerField(
        help_text="Среднее количество дней просрочки"
    )
