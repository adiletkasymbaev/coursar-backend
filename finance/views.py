from rest_framework import status, filters, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Q
from django.utils.timezone import now, timedelta
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from finance.models import Invoice, Payment, Expense, Income
from finance.serializers import (
    InvoiceListSerializer, InvoiceCreateSerializer,
    InvoiceDetailSerializer, InvoiceUpdateSerializer,
    PaymentListSerializer, PaymentCreateSerializer,
    PaymentDetailSerializer,
    ExpenseListSerializer, ExpenseCreateSerializer,
    ExpenseDetailSerializer,
    IncomeListSerializer, IncomeCreateSerializer,
    IncomeDetailSerializer,
    FinanceStatsSerializer
)
from accounts.models import User


class StandardPagination(PageNumberPagination):
    """Стандартная пагинация"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== INVOICE VIEWS ====================

@extend_schema(
    tags=['finance'],
    summary='Список счетов',
    description='Получение списка всех счетов с фильтрацией и пагинацией',
    parameters=[
        OpenApiParameter('student', OpenApiTypes.UUID, description='ID студента'),
        OpenApiParameter('type', OpenApiTypes.STR, description='Тип счёта (monthly/individual/manual)'),
        OpenApiParameter('status', OpenApiTypes.STR, description='Статус (pending/partial/closed/overdue/cancelled)'),
        OpenApiParameter('is_cancelled', OpenApiTypes.BOOL, description='Отменённые счета'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-created_at, -due_date, amount)'),
    ],
    responses={
        200: InvoiceListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class InvoiceListView(generics.ListAPIView):
    """Список счетов с фильтрацией"""
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'type', 'is_cancelled']
    ordering_fields = ['created_at', 'due_date', 'amount']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = Invoice.objects.select_related(
            'student', 'enrollment', 'created_by'
        ).all()

        # Фильтрация по датам
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(created_at__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__lte=date_to)

        # Фильтрация по статусу (поскольку статус вычисляемый)
        status_param = self.request.query_params.get('status')
        if status_param:
            filtered = []
            for inv in queryset:
                if inv.status == status_param:
                    filtered.append(inv.id)
            queryset = queryset.filter(id__in=filtered)

        return queryset


@extend_schema(
    tags=['finance'],
    summary='Создание счёта',
    description='Создание нового счёта для студента',
    request=InvoiceCreateSerializer,
    responses={
        201: InvoiceDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Ежемесячный счёт',
            value={
                'enrollment_id': 'uuid-зачисления',
                'student_id': 'uuid-студента',
                'type': 'monthly',
                'amount': 5000,
                'period_start': '2024-03-01',
                'period_end': '2024-03-31',
                'due_date': '2024-03-10',
                'note': 'Оплата за март'
            },
            status_codes=[201]
        )
    ]
)
class InvoiceCreateView(generics.CreateAPIView):
    """Создание счёта"""
    serializer_class = InvoiceCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema(
    tags=['finance'],
    summary='Детальная информация о счёте',
    description='Получение полной информации о счёте',
    responses={
        200: InvoiceDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class InvoiceDetailView(generics.RetrieveAPIView):
    """Детальная информация о счёте"""
    serializer_class = InvoiceDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Invoice.objects.select_related(
            'student', 'enrollment', 'enrollment__group', 'created_by'
        ).all()


@extend_schema(
    tags=['finance'],
    summary='Обновление счёта',
    description='Обновление существующего счёта',
    request=InvoiceUpdateSerializer,
    responses={
        200: InvoiceDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class InvoiceUpdateView(generics.UpdateAPIView):
    """Обновление счёта"""
    serializer_class = InvoiceUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Invoice.objects.all()


@extend_schema(
    tags=['finance'],
    summary='Удаление счёта',
    description='Удаление счёта (только если нет платежей)',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class InvoiceDeleteView(generics.DestroyAPIView):
    """Удаление счёта"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Invoice.objects.all()

    def perform_destroy(self, instance):
        if instance.payments.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить счёт с платежами'
            })
        instance.delete()


@extend_schema(
    tags=['finance'],
    summary='Отмена счёта',
    description='Аннулирование счёта с указанием причины',
    request=OpenApiTypes.OBJECT,
    responses={
        200: InvoiceDetailSerializer,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Отмена счёта',
            value={'cancellation_note': 'Клиент отказался от услуг'},
            status_codes=[200]
        )
    ]
)
class InvoiceCancelView(APIView):
    """Отмена счёта"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            invoice = Invoice.objects.get(id=id)
        except Invoice.DoesNotExist:
            return Response(
                {'detail': 'Счёт не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        if invoice.is_cancelled:
            return Response(
                {'detail': 'Счёт уже отменён'},
                status=status.HTTP_400_BAD_REQUEST
            )

        cancellation_note = request.data.get('cancellation_note', '')
        invoice.is_cancelled = True
        invoice.cancelled_at = now()
        invoice.cancelled_by = request.user
        invoice.cancellation_note = cancellation_note
        invoice.save()

        return Response(InvoiceDetailSerializer(invoice).data)


# ==================== PAYMENT VIEWS ====================

@extend_schema(
    tags=['finance'],
    summary='Список платежей',
    description='Получение списка всех платежей с фильтрацией',
    parameters=[
        OpenApiParameter('student', OpenApiTypes.UUID, description='ID студента'),
        OpenApiParameter('invoice', OpenApiTypes.UUID, description='ID счёта'),
        OpenApiParameter('cancellation_status', OpenApiTypes.STR, description='Статус аннулирования'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
    ],
    responses={
        200: PaymentListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class PaymentListView(generics.ListAPIView):
    """Список платежей с фильтрацией"""
    serializer_class = PaymentListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'invoice', 'cancellation_status']
    ordering_fields = ['paid_at', 'created_at', 'amount']
    ordering = ['-paid_at']

    def get_queryset(self):
        queryset = Payment.objects.select_related(
            'student', 'invoice', 'accepted_by'
        ).all()

        # Фильтрация по датам
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(paid_at__gte=date_from)
        if date_to:
            queryset = queryset.filter(paid_at__lte=date_to)

        return queryset


@extend_schema(
    tags=['finance'],
    summary='Создание платежа',
    description='Создание нового платежа по счёту',
    request=PaymentCreateSerializer,
    responses={
        201: PaymentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Платёж',
            value={
                'invoice_id': 'uuid-счёта',
                'student_id': 'uuid-студента',
                'amount': 2500,
                'paid_at': '2024-03-15'
            },
            status_codes=[201]
        )
    ]
)
class PaymentCreateView(generics.CreateAPIView):
    """Создание платежа"""
    serializer_class = PaymentCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(accepted_by=self.request.user)


@extend_schema(
    tags=['finance'],
    summary='Детальная информация о платеже',
    description='Получение полной информации о платеже',
    responses={
        200: PaymentDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class PaymentDetailView(generics.RetrieveAPIView):
    """Детальная информация о платеже"""
    serializer_class = PaymentDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Payment.objects.select_related(
            'student', 'invoice', 'accepted_by'
        ).all()


@extend_schema(
    tags=['finance'],
    summary='Запрос на аннулирование платежа',
    description='Запрос на аннулирование платежа (первый шаг)',
    request=OpenApiTypes.OBJECT,
    responses={
        200: PaymentDetailSerializer,
        400: OpenApiTypes.OBJECT
    }
)
class PaymentRequestCancelView(APIView):
    """Запрос на аннулирование платежа"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            payment = Payment.objects.get(id=id)
        except Payment.DoesNotExist:
            return Response(
                {'detail': 'Платёж не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        if payment.cancellation_status == Payment.CancellationStatus.CONFIRMED:
            return Response(
                {'detail': 'Платёж уже аннулирован'},
                status=status.HTTP_400_BAD_REQUEST
            )

        cancellation_note = request.data.get('cancellation_note', '')
        payment.cancellation_status = Payment.CancellationStatus.REQUESTED
        payment.cancellation_note = cancellation_note
        payment.cancellation_requested_by = request.user
        payment.save()

        return Response(PaymentDetailSerializer(payment).data)


@extend_schema(
    tags=['finance'],
    summary='Подтверждение аннулирования платежа',
    description='Подтверждение аннулирования платежа (второй шаг, только директор/админ)',
    responses={
        200: PaymentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT
    }
)
class PaymentConfirmCancelView(APIView):
    """Подтверждение аннулирования платежа"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        # Проверка прав
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только директор или администратор может подтвердить аннулирование'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            payment = Payment.objects.get(id=id)
        except Payment.DoesNotExist:
            return Response(
                {'detail': 'Платёж не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        if payment.cancellation_status != Payment.CancellationStatus.REQUESTED:
            return Response(
                {'detail': 'Платёж не имеет статуса "запрошено аннулирование"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment.cancellation_status = Payment.CancellationStatus.CONFIRMED
        payment.cancelled_by = request.user
        payment.cancelled_at = now()
        payment.save()

        return Response(PaymentDetailSerializer(payment).data)


# ==================== EXPENSE VIEWS ====================

@extend_schema(
    tags=['finance'],
    summary='Список расходов',
    description='Получение списка всех расходов с фильтрацией',
    parameters=[
        OpenApiParameter('category', OpenApiTypes.STR, description='Категория (salary/rent/utility/supply/other)'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-expense_date, -amount)'),
    ],
    responses={
        200: ExpenseListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class ExpenseListView(generics.ListAPIView):
    """Список расходов с фильтрацией"""
    serializer_class = ExpenseListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['category']
    ordering_fields = ['expense_date', 'amount', 'created_at']
    ordering = ['-expense_date']

    def get_queryset(self):
        queryset = Expense.objects.select_related('created_by').all()

        # Фильтрация по датам
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(expense_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(expense_date__lte=date_to)

        return queryset


@extend_schema(
    tags=['finance'],
    summary='Создание расхода',
    description='Создание нового расхода',
    request=ExpenseCreateSerializer,
    responses={
        201: ExpenseDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Расход на аренду',
            value={
                'category': 'rent',
                'amount': 30000,
                'description': 'Аренда офиса за март',
                'expense_date': '2024-03-01'
            },
            status_codes=[201]
        )
    ]
)
class ExpenseCreateView(generics.CreateAPIView):
    """Создание расхода"""
    serializer_class = ExpenseCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema(
    tags=['finance'],
    summary='Детальная информация о расходе',
    description='Получение полной информации о расходе',
    responses={
        200: ExpenseDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class ExpenseDetailView(generics.RetrieveAPIView):
    """Детальная информация о расходе"""
    serializer_class = ExpenseDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Expense.objects.select_related('created_by').all()


@extend_schema(
    tags=['finance'],
    summary='Удаление расхода',
    description='Удаление расхода',
    responses={
        204: None,
        404: OpenApiTypes.OBJECT
    }
)
class ExpenseDeleteView(generics.DestroyAPIView):
    """Удаление расхода"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Expense.objects.all()


# ==================== INCOME VIEWS ====================

@extend_schema(
    tags=['finance'],
    summary='Список доходов',
    description='Получение списка всех доходов с фильтрацией',
    parameters=[
        OpenApiParameter('type', OpenApiTypes.STR, description='Тип дохода (book_sale/material_sale/...)'),
        OpenApiParameter('student', OpenApiTypes.UUID, description='ID студента'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-income_date, -amount)'),
    ],
    responses={
        200: IncomeListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class IncomeListView(generics.ListAPIView):
    """Список доходов с фильтрацией"""
    serializer_class = IncomeListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['type', 'student']
    ordering_fields = ['income_date', 'amount', 'created_at']
    ordering = ['-income_date']

    def get_queryset(self):
        queryset = Income.objects.select_related('student', 'created_by').all()

        # Фильтрация по датам
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(income_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(income_date__lte=date_to)

        return queryset


@extend_schema(
    tags=['finance'],
    summary='Создание дохода',
    description='Создание нового дохода (продажа книг, консультации и т.д.)',
    request=IncomeCreateSerializer,
    responses={
        201: IncomeDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Продажа книги',
            value={
                'type': 'book_sale',
                'amount': 500,
                'description': 'Продажа учебника по Python',
                'income_date': '2024-03-19',
                'student_id': 'uuid-студента'
            },
            status_codes=[201]
        )
    ]
)
class IncomeCreateView(generics.CreateAPIView):
    """Создание дохода"""
    serializer_class = IncomeCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema(
    tags=['finance'],
    summary='Детальная информация о доходе',
    description='Получение полной информации о доходе',
    responses={
        200: IncomeDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class IncomeDetailView(generics.RetrieveAPIView):
    """Детальная информация о доходе"""
    serializer_class = IncomeDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Income.objects.select_related('student', 'created_by').all()


@extend_schema(
    tags=['finance'],
    summary='Удаление дохода',
    description='Удаление дохода',
    responses={
        204: None,
        404: OpenApiTypes.OBJECT
    }
)
class IncomeDeleteView(generics.DestroyAPIView):
    """Удаление дохода"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Income.objects.all()


# ==================== FINANCE STATS VIEW ====================

@extend_schema(
    tags=['finance'],
    summary='Финансовая статистика',
    description='Получение финансовой статистики за период',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, required=True, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, required=True, description='Дата до'),
    ],
    responses={
        200: FinanceStatsSerializer,
        400: OpenApiTypes.OBJECT
    }
)
class FinanceStatsView(APIView):
    """Финансовая статистика"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if not all([date_from, date_to]):
            return Response(
                {'detail': 'Необходимо указать date_from и date_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Счета
        invoices = Invoice.objects.filter(
            created_at__gte=date_from,
            created_at__lte=date_to
        )

        total_invoices = invoices.count()
        total_invoice_amount = invoices.aggregate(total=Sum('amount'))['total'] or 0

        # Платежи
        payments = Payment.objects.filter(
            paid_at__gte=date_from,
            paid_at__lte=date_to,
            cancellation_status=Payment.CancellationStatus.NONE
        )
        total_paid = payments.aggregate(total=Sum('amount'))['total'] or 0

        # Расходы
        expenses = Expense.objects.filter(
            expense_date__gte=date_from,
            expense_date__lte=date_to
        )
        total_expenses = expenses.aggregate(total=Sum('amount'))['total'] or 0

        # Доходы (прочие)
        incomes = Income.objects.filter(
            income_date__gte=date_from,
            income_date__lte=date_to
        )
        total_income = incomes.aggregate(total=Sum('amount'))['total'] or 0

        # Просроченные счета
        overdue_invoices = [inv for inv in invoices if inv.status == 'overdue']
        overdue_count = len(overdue_invoices)
        overdue_amount = sum(inv.remaining for inv in overdue_invoices)

        # Остаток к оплате
        total_remaining = sum(inv.remaining for inv in invoices if not inv.is_cancelled)

        # Чистая прибыль (платежи + прочие доходы - расходы)
        net_profit = total_paid + total_income - total_expenses

        stats = {
            'total_invoices': total_invoices,
            'total_invoice_amount': total_invoice_amount,
            'total_paid': total_paid,
            'total_remaining': total_remaining,
            'total_expenses': total_expenses,
            'total_income': total_income,
            'net_profit': net_profit,
            'overdue_invoices': overdue_count,
            'overdue_amount': overdue_amount
        }

        return Response(stats)
