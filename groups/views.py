from rest_framework import status, filters, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Count, Q
from django.utils.timezone import now
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from rest_framework.generics import DestroyAPIView

from groups.models import Group, Enrollment, Schedule
from groups.serializers import (
    GroupListSerializer, GroupCreateSerializer,
    GroupDetailSerializer, GroupUpdateSerializer,
    EnrollmentListSerializer, EnrollmentCreateSerializer,
    EnrollmentDetailSerializer, EnrollmentUpdateSerializer,
    EnrollmentExitSerializer, EnrollmentFinancialStatsSerializer,
    ScheduleListSerializer, ScheduleCreateSerializer,
    ScheduleDetailSerializer, ScheduleUpdateSerializer,
    GeneralStatisticsSerializer, StudentsStatisticsSerializer,
    GroupsStatisticsSerializer, MentorsStatisticsSerializer,
    GroupInvoiceCreateSerializer
)
from accounts.models import User
from people.models import Student, Mentor
from finance.models import Invoice


class StandardPagination(PageNumberPagination):
    """Стандартная пагинация"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== GROUP VIEWS ====================

@extend_schema(
    tags=['groups'],
    summary='Список групп',
    description='Получение списка всех групп с фильтрацией и пагинацией',
    parameters=[
        OpenApiParameter('course', OpenApiTypes.UUID, description='ID курса'),
        OpenApiParameter('mentor', OpenApiTypes.UUID, description='ID ментора'),
        OpenApiParameter('status', OpenApiTypes.STR, description='Статус группы (recruiting/active/finished/cancelled)'),
        OpenApiParameter('search', OpenApiTypes.STR, description='Поиск по названию'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-started_at, name, -created_at)'),
    ],
    responses={
        200: GroupListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class GroupListView(generics.ListAPIView):
    """Список групп с фильтрацией"""
    serializer_class = GroupListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['course', 'mentor', 'status']
    search_fields = ['name', 'course__name']
    ordering_fields = ['started_at', 'name', 'created_at']
    ordering = ['-started_at']

    def get_queryset(self):
        queryset = Group.objects.select_related(
            'course', 'mentor', 'room'
        ).all()
        if self.request.user.role == 'mentor' and self.request.user.mentor_profile:
            queryset = queryset.filter(mentor=self.request.user.mentor_profile)
        return queryset


@extend_schema(
    tags=['groups'],
    summary='Создание группы',
    description='Создание новой учебной группы',
    request=GroupCreateSerializer,
    responses={
        201: GroupDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Создание группы',
            value={
                'name': 'Python Developer Group 1',
                'course_id': 'uuid-курса',
                'mentor_id': 'uuid-ментора',
                'room_id': 'uuid-аудитории',
                'default_price': 5000,
                'max_students': 12,
                'schedule': [
                    {'day': 'monday', 'time': '18:00'},
                    {'day': 'wednesday', 'time': '18:00'}
                ],
                'started_at': '2024-04-01',
                'status': 'recruiting'
            },
            status_codes=[201]
        )
    ]
)
class GroupCreateView(generics.CreateAPIView):
    """Создание группы"""
    serializer_class = GroupCreateSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(
    tags=['groups'],
    summary='Детальная информация о группе',
    description='Получение полной информации о группе',
    responses={
        200: GroupDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class GroupDetailView(generics.RetrieveAPIView):
    """Детальная информация о группе"""
    serializer_class = GroupDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Group.objects.select_related(
            'course', 'mentor', 'room'
        ).all()


@extend_schema(
    tags=['groups'],
    summary='Обновление группы',
    description='Обновление существующей группы',
    request=GroupUpdateSerializer,
    responses={
        200: GroupDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class GroupUpdateView(generics.UpdateAPIView):
    """Обновление группы"""
    serializer_class = GroupUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Group.objects.all()


@extend_schema(
    tags=['groups'],
    summary='Удаление группы',
    description='Удаление группы (только если нет зачислений)',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class GroupDeleteView(generics.DestroyAPIView):
    """Удаление группы"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Group.objects.all()

    def perform_destroy(self, instance):
        if instance.enrollments.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить группу с зачислениями'
            })
        instance.delete()


# ==================== ENROLLMENT VIEWS ====================

@extend_schema(
    tags=['groups'],
    summary='Список зачислений',
    description='Получение списка всех зачислений с фильтрацией',
    parameters=[
        OpenApiParameter('student', OpenApiTypes.UUID, description='ID студента'),
        OpenApiParameter('group', OpenApiTypes.UUID, description='ID группы'),
        OpenApiParameter('status', OpenApiTypes.STR, description='Статус (active/frozen/completed/expelled/transferred)'),
        OpenApiParameter('contract_status', OpenApiTypes.STR, description='Статус договора'),
    ],
    responses={
        200: EnrollmentListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class EnrollmentListView(generics.ListAPIView):
    """Список зачислений с фильтрацией"""
    serializer_class = EnrollmentListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'group', 'status', 'contract_status']
    ordering_fields = ['enrolled_at', 'student__last_name']
    ordering = ['-enrolled_at']

    def get_queryset(self):
        return Enrollment.objects.select_related(
            'student', 'group', 'group__course', 'created_by'
        ).all()


@extend_schema(
    tags=['groups'],
    summary='Создание зачисления',
    description='Зачисление студента в группу',
    request=EnrollmentCreateSerializer,
    responses={
        201: EnrollmentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Зачисление студента',
            value={
                'student_id': 'uuid-студента',
                'group_id': 'uuid-группы',
                'custom_price': 4500,
                'contract_status': 'pending'
            },
            status_codes=[201]
        )
    ]
)
class EnrollmentCreateView(generics.CreateAPIView):
    """Создание зачисления"""
    serializer_class = EnrollmentCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema(
    tags=['groups'],
    summary='Детальная информация о зачислении',
    description='Получение полной информации о зачислении',
    responses={
        200: EnrollmentDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class EnrollmentDetailView(generics.RetrieveAPIView):
    """Детальная информация о зачислении"""
    serializer_class = EnrollmentDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Enrollment.objects.select_related(
            'student', 'group', 'group__course', 'created_by'
        ).all()


@extend_schema(
    tags=['groups'],
    summary='Финансовая статистика зачисления',
    description='Получение полной финансовой статистики по зачислению: счета, оплаты, баланс, просрочки',
    responses={
        200: EnrollmentFinancialStatsSerializer,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Финансовая статистика зачисления',
            value={
                'total_invoiced': 15000,
                'total_paid': 10000,
                'balance': 5000,
                'is_overdue': True,
                'overdue_since': '2024-02-10',
                'overdue_days': 43,
                'overdue_amount': 5000,
                'total_pending': 8000,
                'overdue_invoices_count': 2
            },
            status_codes=[200]
        )
    ]
)
class EnrollmentFinancialStatsView(generics.RetrieveAPIView):
    """Финансовая статистика зачисления"""
    serializer_class = EnrollmentFinancialStatsSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Enrollment.objects.all()

    def retrieve(self, request, *args, **kwargs):
        enrollment = self.get_object()
        stats = enrollment.get_financial_stats()
        serializer = self.get_serializer(stats)
        return Response(serializer.data)


@extend_schema(
    tags=['groups'],
    summary='Обновление зачисления',
    description='Обновление существующего зачисления',
    request=EnrollmentUpdateSerializer,
    responses={
        200: EnrollmentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class EnrollmentUpdateView(generics.UpdateAPIView):
    """Обновление зачисления"""
    serializer_class = EnrollmentUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Enrollment.objects.all()


@extend_schema(
    tags=['groups'],
    summary='Отчисление студента',
    description='Отчисление студента из группы с указанием причины',
    request=EnrollmentExitSerializer,
    responses={
        200: EnrollmentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Отчисление',
            value={
                'exit_reason': 'financial',
                'exit_comment': 'Не может оплатить',
                'exited_at': '2024-03-19'
            },
            status_codes=[200]
        )
    ]
)
class EnrollmentExitView(APIView):
    """Отчисление студента"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            enrollment = Enrollment.objects.get(id=id)
        except Enrollment.DoesNotExist:
            return Response(
                {'detail': 'Зачисление не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        if enrollment.status not in [Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]:
            return Response(
                {'detail': 'Можно отчислить только активного или замороженного студента'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = EnrollmentExitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        enrollment.status = Enrollment.Status.EXPELLED
        enrollment.exit_reason = serializer.validated_data['exit_reason']
        enrollment.exit_comment = serializer.validated_data.get('exit_comment', '')
        enrollment.exited_at = serializer.validated_data.get('exited_at', now().date())
        enrollment.save()

        return Response(EnrollmentDetailSerializer(enrollment).data)


@extend_schema(
    tags=['groups'],
    summary='Заморозка студента',
    description='Временная заморозка обучения студента',
    request=OpenApiTypes.OBJECT,
    responses={
        200: EnrollmentDetailSerializer,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Заморозка',
            value={'freeze_until': '2024-06-01'},
            status_codes=[200]
        )
    ]
)
class EnrollmentFreezeView(APIView):
    """Заморозка студента"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            enrollment = Enrollment.objects.get(id=id)
        except Enrollment.DoesNotExist:
            return Response(
                {'detail': 'Зачисление не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        if enrollment.status != Enrollment.Status.ACTIVE:
            return Response(
                {'detail': 'Можно заморозить только активного студента'},
                status=status.HTTP_400_BAD_REQUEST
            )

        freeze_until = request.data.get('freeze_until')
        if not freeze_until:
            return Response(
                {'detail': 'Необходимо указать freeze_until'},
                status=status.HTTP_400_BAD_REQUEST
            )

        enrollment.status = Enrollment.Status.FROZEN
        enrollment.freeze_until = freeze_until
        enrollment.save()

        return Response(EnrollmentDetailSerializer(enrollment).data)


@extend_schema(
    tags=['groups'],
    summary='Перевод студента в другую группу',
    description='Перевод студента из одной группы в другую',
    request=OpenApiTypes.OBJECT,
    responses={
        200: EnrollmentDetailSerializer,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Перевод',
            value={'new_group_id': 'uuid-новой-группы'},
            status_codes=[200]
        )
    ]
)
class EnrollmentTransferView(APIView):
    """Перевод студента в другую группу"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            enrollment = Enrollment.objects.get(id=id)
        except Enrollment.DoesNotExist:
            return Response(
                {'detail': 'Зачисление не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        if enrollment.status != Enrollment.Status.ACTIVE:
            return Response(
                {'detail': 'Можно перевести только активного студента'},
                status=status.HTTP_400_BAD_REQUEST
            )

        new_group_id = request.data.get('new_group_id')
        if not new_group_id:
            return Response(
                {'detail': 'Необходимо указать new_group_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            new_group = Group.objects.get(id=new_group_id)
        except Group.DoesNotExist:
            return Response(
                {'detail': 'Новая группа не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Создаём новое зачисление
        new_enrollment = Enrollment.objects.create(
            student=enrollment.student,
            group=new_group,
            custom_price=enrollment.custom_price,
            locked_price=enrollment.locked_price,
            enrolled_at=now().date(),
            created_by=request.user,
            contract_status=enrollment.contract_status
        )

        # Обновляем старое зачисление
        enrollment.status = Enrollment.Status.TRANSFERRED
        enrollment.transferred_to = new_enrollment
        enrollment.exited_at = now().date()
        enrollment.exit_reason = Enrollment.ExitReason.TRANSFERRED
        enrollment.save()

        return Response(EnrollmentDetailSerializer(new_enrollment).data)


@extend_schema(
    tags=['groups'],
    summary='Массовое создание счетов группе',
    description='Создание ежемесячных счетов всем активным студентам в группе. '
                'Цена берётся из custom_price зачисления (если есть) или из default_price группы/курса.',
    request=GroupInvoiceCreateSerializer,
    responses={
        201: OpenApiTypes.OBJECT,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Создание счетов на март',
            value={
                'period_start': '2024-03-01',
                'period_end': '2024-03-31',
                'due_date': '2024-03-10',
                'note': 'Оплата за март 2024'
            },
            status_codes=[201]
        )
    ]
)
class GroupInvoiceCreateView(APIView):
    """Массовое создание счетов всем активным студентам группы"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            group = Group.objects.get(id=id)
        except Group.DoesNotExist:
            return Response(
                {'detail': 'Группа не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = GroupInvoiceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        period_start = serializer.validated_data['period_start']
        period_end = serializer.validated_data['period_end']
        due_date = serializer.validated_data['due_date']
        note = serializer.validated_data.get('note', '')

        # Получаем только активные зачисления
        active_enrollments = Enrollment.objects.filter(
            group=group,
            status=Enrollment.Status.ACTIVE
        ).select_related('student')

        if not active_enrollments.exists():
            return Response(
                {'detail': 'В группе нет активных студентов'},
                status=status.HTTP_400_BAD_REQUEST
            )

        created_invoices = []
        skipped_count = 0

        for enrollment in active_enrollments:
            # Используем effective_price зачисления
            amount = enrollment.effective_price

            # Проверяем, нет ли уже счёта на этот период
            existing_invoice = Invoice.objects.filter(
                enrollment=enrollment,
                period_start=period_start,
                period_end=period_end,
                is_cancelled=False
            ).exists()

            if existing_invoice:
                skipped_count += 1
                continue

            # Создаём счёт
            invoice = Invoice.objects.create(
                enrollment=enrollment,
                student=enrollment.student,
                type=Invoice.Type.MONTHLY,
                amount=amount,
                period_start=period_start,
                period_end=period_end,
                due_date=due_date,
                note=note,
                created_by=request.user
            )
            created_invoices.append({
                'id': str(invoice.id),
                'student': f"{enrollment.student.last_name} {enrollment.student.first_name}",
                'amount': amount
            })

        return Response({
            'created_count': len(created_invoices),
            'skipped_count': skipped_count,
            'invoices': created_invoices
        }, status=status.HTTP_201_CREATED)


# ==================== SCHEDULE VIEWS ====================

@extend_schema(
    tags=['schedule'],
    summary='Список расписаний',
    description='Получение списка всех элементов расписания с фильтрацией',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, description='ID группы'),
        OpenApiParameter('day_of_week', OpenApiTypes.STR, description='День недели (monday/tuesday/...)'),
        OpenApiParameter('is_active', OpenApiTypes.BOOL, description='Активные расписания'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (day_of_week, start_time)'),
    ],
    responses={
        200: ScheduleListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class ScheduleListView(generics.ListAPIView):
    """Список расписаний с фильтрацией"""
    serializer_class = ScheduleListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['group', 'day_of_week', 'is_active']
    ordering_fields = ['day_of_week', 'start_time']
    ordering = ['day_of_week', 'start_time']

    def get_queryset(self):
        queryset = Schedule.objects.select_related(
            'group', 'group__course', 'room'
        ).all()
        return queryset


@extend_schema(
    tags=['schedule'],
    summary='Создание элемента расписания',
    description='Создание нового элемента расписания для группы',
    request=ScheduleCreateSerializer,
    responses={
        201: ScheduleDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Постоянное расписание',
            value={
                'group_id': 'uuid-группы',
                'day_of_week': 'monday',
                'start_time': '18:00',
                'end_time': '20:00',
                'note': 'Основная группа'
            },
            status_codes=[201]
        ),
        OpenApiExample(
            'Временное расписание',
            value={
                'group_id': 'uuid-группы',
                'day_of_week': 'saturday',
                'start_time': '14:00',
                'end_time': '16:00',
                'valid_until': '2024-06-30',
                'note': 'Временная группа до конца учебного года'
            },
            status_codes=[201]
        )
    ]
)
class ScheduleCreateView(generics.CreateAPIView):
    """Создание элемента расписания"""
    serializer_class = ScheduleCreateSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(
    tags=['schedule'],
    summary='Детальная информация о расписании',
    description='Получение полной информации об элементе расписания',
    responses={
        200: ScheduleDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class ScheduleDetailView(generics.RetrieveAPIView):
    """Детальная информация о расписании"""
    serializer_class = ScheduleDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Schedule.objects.select_related(
            'group', 'group__course', 'room'
        ).all()


@extend_schema(
    tags=['schedule'],
    summary='Обновление расписания',
    description='Обновление существующего элемента расписания',
    request=ScheduleUpdateSerializer,
    responses={
        200: ScheduleDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class ScheduleUpdateView(generics.UpdateAPIView):
    """Обновление расписания"""
    serializer_class = ScheduleUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Schedule.objects.all()


@extend_schema(
    tags=['schedule'],
    summary='Удалить расписание',
    description='Удаление расписания по ID',
    responses={
        204: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class ScheduleDeleteView(DestroyAPIView):
    """Удаление расписания"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Schedule.objects.all()


@extend_schema(
    tags=['schedule'],
    summary='Расписание группы',
    description='Получение расписания конкретной группы',
    parameters=[
        OpenApiParameter('is_active', OpenApiTypes.BOOL, description='Только активные расписания'),
    ],
    responses={
        200: ScheduleListSerializer(many=True),
        404: OpenApiTypes.OBJECT
    }
)
class GroupScheduleView(generics.ListAPIView):
    """Расписание конкретной группы"""
    serializer_class = ScheduleListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        group_id = self.kwargs.get('group_id')
        queryset = Schedule.objects.filter(
            group_id=group_id
        ).select_related('group', 'room').order_by('day_of_week', 'start_time')

        # Фильтрация по активности
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        return queryset


# ==================== STATISTICS VIEWS ====================

@extend_schema(
    tags=['statistics'],
    summary='Общая статистика',
    description='Получение общей статистики по студентам, группам и менторам',
    responses={
        200: GeneralStatisticsSerializer,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Пример ответа',
            value={
                'students': {
                    'total': 150,
                    'active': 120
                },
                'groups': {
                    'total': 25,
                    'by_status': {
                        'recruiting': 5,
                        'active': 15,
                        'finished': 3,
                        'cancelled': 2
                    }
                },
                'mentors': {
                    'total': 10,
                    'active': 8
                }
            },
            status_codes=['200']
        )
    ]
)
class StatisticsGeneralView(APIView):
    """Общая статистика"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Студенты
        total_students = Student.objects.count()
        active_students = Student.objects.filter(
            enrollments__status=Enrollment.Status.ACTIVE
        ).distinct().count()

        # Группы
        total_groups = Group.objects.count()
        groups_by_status = dict(
            Group.objects.values_list('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

        # Менторы
        total_mentors = Mentor.objects.count()
        active_mentors = Mentor.objects.filter(is_active=True).count()

        return Response({
            'students': {
                'total': total_students,
                'active': active_students
            },
            'groups': {
                'total': total_groups,
                'by_status': groups_by_status
            },
            'mentors': {
                'total': total_mentors,
                'active': active_mentors
            }
        })


@extend_schema(
    tags=['statistics'],
    summary='Статистика по студентам',
    description='Статистика по студентам: распределение по группам и статусам',
    responses={
        200: StudentsStatisticsSerializer,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Пример ответа',
            value={
                'total': 150,
                'by_status': {
                    'active': 120,
                    'frozen': 10,
                    'completed': 15,
                    'expelled': 5
                },
                'in_groups': [
                    {
                        'group__id': 'abc123...',
                        'group__name': 'Python-1',
                        'student_count': 12
                    }
                ],
                'in_multiple_groups': [
                    {
                        'student__id': 'def456...',
                        'student__last_name': 'Иванов',
                        'student__first_name': 'Иван',
                        'groups_count': 2
                    }
                ]
            },
            status_codes=['200']
        )
    ]
)
class StatisticsStudentsView(APIView):
    """Статистика по студентам"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Общее количество студентов
        total_students = Student.objects.count()

        # Студенты по статусам зачислений
        students_by_status = dict(
            Enrollment.objects.values_list('status')
            .annotate(count=Count('id', distinct=True))
            .order_by('status')
        )

        # Студенты в активных группах (по группам)
        students_in_groups = Enrollment.objects.filter(
            status=Enrollment.Status.ACTIVE
        ).values('group__id', 'group__name').annotate(
            student_count=Count('student', distinct=True)
        ).order_by('-student_count')

        # Топ студентов по количеству групп (если студент в нескольких группах)
        students_multiple_groups = Enrollment.objects.filter(
            status=Enrollment.Status.ACTIVE
        ).values('student__id', 'student__last_name', 'student__first_name').annotate(
            groups_count=Count('group')
        ).filter(groups_count__gt=1).order_by('-groups_count')[:10]

        return Response({
            'total': total_students,
            'by_status': students_by_status,
            'in_groups': list(students_in_groups),
            'in_multiple_groups': list(students_multiple_groups)
        })


@extend_schema(
    tags=['statistics'],
    summary='Статистика по группам',
    description='Статистика по группам: количество, распределение по статусам и курсам',
    responses={
        200: GroupsStatisticsSerializer,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Пример ответа',
            value={
                'total': 25,
                'by_status': [
                    {'status': 'active', 'count': 15},
                    {'status': 'recruiting', 'count': 5},
                    {'status': 'finished', 'count': 3},
                    {'status': 'cancelled', 'count': 2}
                ],
                'by_course': [
                    {'course__id': 'uuid-1', 'course__name': 'Python', 'count': 10},
                    {'course__id': 'uuid-2', 'course__name': 'Frontend', 'count': 8}
                ],
                'by_mentor': [
                    {'mentor__id': 'uuid-1', 'mentor__full_name': 'Ментор Иванов', 'count': 5},
                    {'mentor__id': 'uuid-2', 'mentor__full_name': 'Ментор Петров', 'count': 3}
                ],
                'active_groups': [
                    {
                        'id': 'uuid-1',
                        'name': 'Python-1',
                        'course__name': 'Python',
                        'mentor__full_name': 'Ментор Иванов',
                        'student_count': 12,
                        'max_students': 15
                    }
                ]
            },
            status_codes=['200']
        )
    ]
)
class StatisticsGroupsView(APIView):
    """Статистика по группам"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Общее количество групп
        total_groups = Group.objects.count()

        # Группы по статусам
        groups_by_status = list(
            Group.objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )

        # Группы по курсам
        groups_by_course = list(
            Group.objects.values('course__id', 'course__name')
            .annotate(count=Count('id'))
            .order_by('-count')
        )

        # Группы по менторам
        groups_by_mentor = list(
            Group.objects.values('mentor__id', 'mentor__full_name')
            .annotate(count=Count('id'))
            .order_by('-count')
        )

        # Активные группы с количеством студентов
        active_groups = Group.objects.filter(
            status=Group.Status.ACTIVE
        ).annotate(
            student_count=Count('enrollments', filter=Q(enrollments__status=Enrollment.Status.ACTIVE))
        ).values('id', 'name', 'course__name', 'mentor__full_name', 'student_count', 'max_students').order_by('-student_count')

        return Response({
            'total': total_groups,
            'by_status': groups_by_status,
            'by_course': groups_by_course,
            'by_mentor': groups_by_mentor,
            'active_groups': list(active_groups)
        })


@extend_schema(
    tags=['statistics'],
    summary='Статистика по менторам',
    description='Статистика по менторам: количество групп у каждого ментора',
    responses={
        200: MentorsStatisticsSerializer,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Пример ответа',
            value={
                'total': 10,
                'active': 8,
                'mentors': [
                    {
                        'id': 'uuid-1',
                        'full_name': 'Ментор Иванов',
                        'is_active': True,
                        'groups_count': 5,
                        'active_groups_count': 3,
                        'active_students_count': 30
                    },
                    {
                        'id': 'uuid-2',
                        'full_name': 'Ментор Петров',
                        'is_active': True,
                        'groups_count': 3,
                        'active_groups_count': 2,
                        'active_students_count': 18
                    }
                ],
                'without_groups': [
                    {
                        'id': 'uuid-3',
                        'full_name': 'Ментор Сидоров',
                        'is_active': True
                    }
                ]
            },
            status_codes=['200']
        )
    ]
)
class StatisticsMentorsView(APIView):
    """Статистика по менторам"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Общее количество менторов
        total_mentors = Mentor.objects.count()
        active_mentors = Mentor.objects.filter(is_active=True).count()

        # Количество групп у каждого ментора
        mentors_groups = Mentor.objects.annotate(
            groups_count=Count('group')
        ).annotate(
            active_groups_count=Count('group', filter=Q(group__status=Group.Status.ACTIVE))
        ).annotate(
            active_students_count=Count('group__enrollments', filter=Q(group__enrollments__status=Enrollment.Status.ACTIVE))
        ).values('id', 'full_name', 'is_active', 'groups_count', 'active_groups_count', 'active_students_count').order_by('-groups_count')

        # Менторы без групп
        mentors_without_groups = Mentor.objects.annotate(
            groups_count=Count('group')
        ).filter(groups_count=0).values('id', 'full_name', 'is_active')

        return Response({
            'total': total_mentors,
            'active': active_mentors,
            'mentors': list(mentors_groups),
            'without_groups': list(mentors_without_groups)
        })
