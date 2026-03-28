from rest_framework import status, filters, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Q
from django.utils.timezone import now, timedelta
from datetime import datetime
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from finance.models import Invoice, Payment, Expense, Income
from finance.serializers import (
    InvoiceListSerializer, InvoiceCreateSerializer,
    InvoiceDetailSerializer, InvoiceUpdateSerializer,
    PaymentListSerializer, PaymentCreateSerializer,
    PaymentDetailSerializer,
    ExpenseListSerializer, ExpenseCreateSerializer, ExpenseUpdateSerializer,
    ExpenseDetailSerializer,
    IncomeListSerializer, IncomeCreateSerializer, IncomeUpdateSerializer,
    IncomeDetailSerializer,
    FinanceStatsSerializer
)
from accounts.models import User
from groups.models import Enrollment
from people.models import Student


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
        ),
        OpenApiExample(
            'Счёт с указанием периода',
            value={
                'enrollment_id': 'uuid-зачисления',
                'student_id': 'uuid-студента',
                'type': 'monthly',
                'amount': 5000,
                'period_start': '2024-03-01',
                'period_end': '2024-03-31',
                'due_date': '2024-03-10',
                'period_month': '2024-03',
                'note': 'Оплата за март 2024'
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
            'Платёж наличными',
            value={
                'invoice_id': 'uuid-счёта',
                'student_id': 'uuid-студента',
                'amount': 5000,
                'paid_at': '2024-03-28',
                'note': 'Оплата наличными'
            },
            status_codes=[201]
        ),
        OpenApiExample(
            'Платёж с комментарием',
            value={
                'invoice_id': 'uuid-счёта',
                'student_id': 'uuid-студента',
                'amount': 2500,
                'paid_at': '2024-03-15',
                'note': 'Перевод на карту Сбербанк'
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
    summary='Быстрое создание платежа',
    description='Быстрое создание платежа для студента. Автоматически создаёт счёт типа manual если нет неоплаченных счетов. '
                'Идеально для записи оплаты "на месте" когда студент приносит наличные или делает перевод.',
    request=OpenApiTypes.OBJECT,
    responses={
        201: PaymentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Быстрый платёж с существующим счётом',
            value={
                'student_id': 'uuid-студента',
                'amount': 5000,
                'paid_at': '2024-03-28',
                'note': 'Оплата за март (наличные)'
            },
            status_codes=[201]
        ),
        OpenApiExample(
            'Быстрый платёж с авто-созданием счёта',
            value={
                'student_id': 'uuid-студента',
                'enrollment_id': 'uuid-зачисления',
                'amount': 5000,
                'paid_at': '2024-03-28',
                'note': 'Оплата за март'
            },
            status_codes=[201]
        )
    ]
)
class PaymentQuickCreateView(APIView):
    """
    Быстрое создание платежа для студента.
    
    Логика:
    1. Если есть неоплаченные счета (pending/partial) → платёж идёт на первый неоплаченный
    2. Если нет счетов → автоматически создаётся счёт типа manual
    3. Если указан enrollment_id → платёж привязывается к счёту этого зачисления
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        student_id = request.data.get('student_id')
        enrollment_id = request.data.get('enrollment_id')
        amount = request.data.get('amount')
        paid_at = request.data.get('paid_at', str(now().date()))
        note = request.data.get('note', '')

        # Валидация обязательных полей
        if not student_id:
            return Response(
                {'detail': 'Необходимо указать student_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if not amount:
            return Response(
                {'detail': 'Необходимо указать amount'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            return Response(
                {'detail': 'Студент не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            amount = int(amount)
            if amount <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            return Response(
                {'detail': 'Сумма должна быть положительным числом'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Пытаемся найти дату в формате YYYY-MM-DD
        try:
            paid_at_date = datetime.strptime(paid_at, '%Y-%m-%d').date()
        except ValueError:
            paid_at_date = now().date()

        # Определяем счёт для оплаты
        invoice = None

        if enrollment_id:
            # Если указан enrollment → ищем счёт этого зачисления
            try:
                enrollment = Enrollment.objects.get(id=enrollment_id)
                if enrollment.student != student:
                    return Response(
                        {'detail': 'Зачисление принадлежит другому студенту'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except Enrollment.DoesNotExist:
                return Response(
                    {'detail': 'Зачисление не найдено'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Ищем неоплаченный счёт зачисления (is_cancelled=False и remaining > 0)
            for inv in Invoice.objects.filter(
                enrollment=enrollment,
                is_cancelled=False
            ).order_by('due_date'):
                if inv.remaining > 0:
                    invoice = inv
                    break

        if not invoice:
            # Ищем любой неоплаченный счёт студента (is_cancelled=False и remaining > 0)
            for inv in Invoice.objects.filter(
                student=student,
                is_cancelled=False
            ).order_by('due_date'):
                if inv.remaining > 0:
                    invoice = inv
                    break

        if not invoice:
            # Нет неоплаченных счетов → создаём новый счёт типа manual
            invoice = Invoice.objects.create(
                student=student,
                enrollment_id=enrollment_id,
                type=Invoice.Type.MANUAL,
                amount=amount,
                period_start=paid_at_date,
                period_end=paid_at_date,
                due_date=paid_at_date,
                note=note,
                created_by=request.user
            )

        # Проверяем что платёж не превышает остаток
        if amount > invoice.remaining:
            return Response(
                {'detail': f'Сумма платежа ({amount}) превышает остаток по счёту ({invoice.remaining})'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Создаём платёж
        payment = Payment.objects.create(
            invoice=invoice,
            student=student,
            amount=amount,
            paid_at=paid_at_date,
            accepted_by=request.user,
            note=note  # Сохраняем комментарий
        )

        return Response(PaymentDetailSerializer(payment).data, status=status.HTTP_201_CREATED)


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
@extend_schema(
    methods=['PUT'],
    tags=['finance'],
    summary='Обновление расхода (полное)',
    description='Полное обновление существующего расхода',
    request=ExpenseUpdateSerializer,
    responses={
        200: ExpenseDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Полное обновление',
            value={
                'category': 'utility',
                'amount': 40000,
                'description': 'Коммунальные услуги за март',
                'expense_date': '2024-03-01'
            },
            status_codes=[200]
        )
    ]
)
@extend_schema(
    methods=['PATCH'],
    tags=['finance'],
    summary='Обновление расхода (частичное)',
    description='Частичное обновление существующего расхода',
    request=ExpenseUpdateSerializer,
    responses={
        200: ExpenseDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Изменение суммы',
            value={'amount': 35000},
            status_codes=[200]
        ),
        OpenApiExample(
            'Изменение описания',
            value={'description': 'Новое описание'},
            status_codes=[200]
        )
    ]
)
@extend_schema(
    methods=['DELETE'],
    tags=['finance'],
    summary='Удаление расхода',
    description='Удаление существующего расхода',
    responses={
        204: None,
        404: OpenApiTypes.OBJECT
    }
)
class ExpenseDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Детальная информация о расходе + обновление + удаление"""
    serializer_class = ExpenseDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Expense.objects.select_related('created_by').all()

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return ExpenseUpdateSerializer
        return ExpenseDetailSerializer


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
@extend_schema(
    methods=['PUT'],
    tags=['finance'],
    summary='Обновление дохода (полное)',
    description='Полное обновление существующего дохода',
    request=IncomeUpdateSerializer,
    responses={
        200: IncomeDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Полное обновление',
            value={
                'type': 'material_sale',
                'amount': 800,
                'description': 'Продажа учебных материалов',
                'income_date': '2024-03-01',
                'student_id': 'uuid-студента'
            },
            status_codes=[200]
        )
    ]
)
@extend_schema(
    methods=['PATCH'],
    tags=['finance'],
    summary='Обновление дохода (частичное)',
    description='Частичное обновление существующего дохода',
    request=IncomeUpdateSerializer,
    responses={
        200: IncomeDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Изменение суммы',
            value={'amount': 700},
            status_codes=[200]
        ),
        OpenApiExample(
            'Изменение описания',
            value={'description': 'Обновлённое описание'},
            status_codes=[200]
        )
    ]
)
@extend_schema(
    methods=['DELETE'],
    tags=['finance'],
    summary='Удаление дохода',
    description='Удаление существующего дохода',
    responses={
        204: None,
        404: OpenApiTypes.OBJECT
    }
)
class IncomeDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Детальная информация о доходе + обновление + удаление"""
    serializer_class = IncomeDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Income.objects.select_related('student', 'created_by').all()

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return IncomeUpdateSerializer
        return IncomeDetailSerializer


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

        # Расходы по категориям
        expenses_by_category = expenses.values('category').annotate(
            category_total=Sum('amount')
        )
        expenses_by_category_dict = {
            item['category']: item['category_total']
            for item in expenses_by_category
        }

        # Доходы (прочие)
        incomes = Income.objects.filter(
            income_date__gte=date_from,
            income_date__lte=date_to
        )
        total_income = incomes.aggregate(total=Sum('amount'))['total'] or 0

        # Доходы по типам
        incomes_by_type = incomes.values('type').annotate(
            type_total=Sum('amount')
        )
        incomes_by_type_dict = {
            item['type']: item['type_total']
            for item in incomes_by_type
        }

        # Просроченные счета
        overdue_invoices = [inv for inv in invoices if inv.status == 'overdue']
        overdue_count = len(overdue_invoices)
        overdue_amount = sum(inv.remaining for inv in overdue_invoices)

        # Остаток к оплате
        total_remaining = sum(inv.remaining for inv in invoices if not inv.is_cancelled)

        # Чистая прибыль (платежи + прочие доходы - расходы)
        net_profit = total_paid + total_income - total_expenses

        # Метрики эффективности
        # Процент оплаты счетов
        payment_rate = round((total_paid / total_invoice_amount * 100), 2) if total_invoice_amount > 0 else 0

        # Средний чек (средняя сумма платежа)
        average_check = round(total_paid / payments.count(), 2) if payments.exists() else 0

        # Средняя просрочка (среднее количество дней по просроченным счетам)
        avg_overdue_days = 0
        if overdue_invoices:
            avg_overdue_days = round(
                sum(inv.overdue_days for inv in overdue_invoices) / len(overdue_invoices)
            )

        stats = {
            'total_invoices': total_invoices,
            'total_invoice_amount': total_invoice_amount,
            'total_paid': total_paid,
            'total_remaining': total_remaining,
            'total_expenses': total_expenses,
            'expenses_by_category': expenses_by_category_dict,
            'total_income': total_income,
            'incomes_by_type': incomes_by_type_dict,
            'net_profit': net_profit,
            'overdue_invoices': overdue_count,
            'overdue_amount': overdue_amount,
            # Метрики эффективности
            'payment_rate': payment_rate,
            'average_check': average_check,
            'avg_overdue_days': avg_overdue_days,
        }

        return Response(stats)
