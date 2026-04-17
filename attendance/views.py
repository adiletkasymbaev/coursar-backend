from rest_framework import status, generics, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from attendance.models import Attendance, MentorAttendance, MentorQRToken
from attendance.serializers import (
    AttendanceListSerializer,
    AttendanceCreateSerializer,
    AttendanceUpdateSerializer,
    AttendanceBulkCreateSerializer,
    MentorAttendanceListSerializer,
    MentorAttendanceDetailSerializer,
    MentorAttendanceStatsSerializer,
    MentorQRTokenSerializer,
    MentorQRTokenCreateSerializer,
    MentorCheckInSerializer,
    MentorCheckOutSerializer,
    UserWithRoleSerializer,
    UserAttendanceSerializer,
    TodayAttendanceSerializer,
    MentorAttendanceCancelSerializer,
    MentorAttendanceArchiveSerializer,
)
from accounts.models import User


class AttendancePagination(PageNumberPagination):
    """Пагинация для посещаемости"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


@extend_schema(
    tags=['attendance'],
    summary='Список посещаемости',
    description='Получение списка записей посещаемости с фильтрацией и пагинацией',
    parameters=[
        OpenApiParameter('student', OpenApiTypes.UUID, description='ID студента'),
        OpenApiParameter('group', OpenApiTypes.UUID, description='ID группы'),
        OpenApiParameter('enrollment', OpenApiTypes.UUID, description='ID зачисления'),
        OpenApiParameter('lesson_date', OpenApiTypes.DATE, description='Дата занятия'),
        OpenApiParameter('lesson_date__gte', OpenApiTypes.DATE, description='Дата от (включительно)'),
        OpenApiParameter('lesson_date__lte', OpenApiTypes.DATE, description='Дата до (включительно)'),
        OpenApiParameter('status', OpenApiTypes.STR, description='Статус (present/absent/late/trial)'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-lesson_date, lesson_date, -marked_at)'),
    ],
    responses={
        200: AttendanceListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class AttendanceListView(generics.ListAPIView):
    """Список записей посещаемости с фильтрацией"""
    serializer_class = AttendanceListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = AttendancePagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'group', 'enrollment', 'lesson_date', 'status']
    ordering_fields = ['lesson_date', 'marked_at', 'student__last_name']
    ordering = ['-lesson_date']

    def get_queryset(self):
        return Attendance.objects.select_related(
            'student', 'group', 'enrollment', 'marked_by',
            'enrollment__student', 'group__course', 'group__mentor'
        ).all()


@extend_schema(
    tags=['attendance'],
    summary='Создание записи посещаемости',
    description='Создание новой записи посещаемости для студента',
    request=AttendanceCreateSerializer,
    responses={
        201: AttendanceListSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Зачисленный студент',
            value={
                'enrollment_id': 'uuid-зачисления',
                'student_id': 'uuid-студента',
                'group_id': 'uuid-группы',
                'lesson_date': '2024-03-19',
                'status': 'present',
                'note': ''
            },
            status_codes=[201]
        ),
        OpenApiExample(
            'Пробное занятие',
            value={
                'student_id': 'uuid-студента',
                'group_id': 'uuid-группы',
                'lesson_date': '2024-03-19',
                'status': 'trial',
                'note': 'Понравилось, хочет продолжить'
            },
            status_codes=[201]
        )
    ]
)
class AttendanceCreateView(generics.CreateAPIView):
    """Создание записи посещаемости"""
    serializer_class = AttendanceCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(marked_by=self.request.user)


@extend_schema(
    tags=['attendance'],
    summary='Получение записи посещаемости',
    description='Получение детальной информации о записи посещаемости',
    responses={
        200: AttendanceListSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class AttendanceDetailView(generics.RetrieveAPIView):
    """Детальная информация о записи посещаемости"""
    serializer_class = AttendanceListSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Attendance.objects.select_related(
            'student', 'group', 'enrollment', 'marked_by'
        ).all()


@extend_schema(
    tags=['attendance'],
    summary='Обновление записи посещаемости',
    description='Обновление существующей записи посещаемости',
    request=AttendanceUpdateSerializer,
    responses={
        200: AttendanceListSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Изменение статуса',
            value={
                'status': 'late',
                'note': 'Опоздал на 15 минут'
            },
            status_codes=[200]
        )
    ]
)
class AttendanceUpdateView(generics.UpdateAPIView):
    """Обновление записи посещаемости"""
    serializer_class = AttendanceUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Attendance.objects.all()

    def perform_update(self, serializer):
        serializer.save(marked_by=self.request.user)


@extend_schema(
    tags=['attendance'],
    summary='Удаление записи посещаемости',
    description='Удаление записи посещаемости (только для автора или администратора)',
    responses={
        204: None,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class AttendanceDeleteView(generics.DestroyAPIView):
    """Удаление записи посещаемости"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Attendance.objects.all()

    def perform_destroy(self, instance):
        # Проверка прав: только автор или администратор/директор может удалить
        user = self.request.user
        if user.role not in [User.Role.ADMIN, User.Role.DIRECTOR]:
            if instance.marked_by != user:
                self.permission_denied(
                    self.request,
                    message='Только автор записи или администратор может удалить посещаемость'
                )
        instance.delete()


@extend_schema(
    tags=['attendance'],
    summary='Массовое создание записей посещаемости',
    description='Массовое создание записей посещаемости для группы на одну дату',
    request=AttendanceBulkCreateSerializer,
    responses={
        201: AttendanceListSerializer(many=True),
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Посещаемость группы',
            value={
                'group_id': 'uuid-группы',
                'lesson_date': '2024-03-19',
                'attendances': [
                    {'student_id': 'uuid-1', 'status': 'present', 'note': ''},
                    {'student_id': 'uuid-2', 'status': 'absent', 'note': 'Болеет'},
                    {'student_id': 'uuid-3', 'status': 'late', 'note': 'Опоздал'}
                ]
            },
            status_codes=[201]
        )
    ]
)
class AttendanceBulkCreateView(APIView):
    """Массовое создание записей посещаемости"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AttendanceBulkCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        attendances = serializer.save()
        
        return Response(
            AttendanceListSerializer(attendances, many=True).data,
            status=status.HTTP_201_CREATED
        )


@extend_schema(
    tags=['attendance'],
    summary='Статистика посещаемости группы',
    description='Получение статистики посещаемости для группы за период',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, required=True, description='ID группы'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, required=True, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, required=True, description='Дата до'),
    ],
    responses={
        200: OpenApiTypes.OBJECT,
        400: OpenApiTypes.OBJECT
    }
)
class AttendanceStatsView(APIView):
    """Статистика посещаемости"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from django.db.models import Count, Q
        
        group_id = request.query_params.get('group')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if not all([group_id, date_from, date_to]):
            return Response(
                {'detail': 'Необходимо указать group, date_from и date_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = Attendance.objects.filter(
            group_id=group_id,
            lesson_date__gte=date_from,
            lesson_date__lte=date_to
        )

        stats = {
            'total': queryset.count(),
            'present': queryset.filter(status=Attendance.Status.PRESENT).count(),
            'absent': queryset.filter(status=Attendance.Status.ABSENT).count(),
            'late': queryset.filter(status=Attendance.Status.LATE).count(),
            'trial': queryset.filter(status=Attendance.Status.TRIAL).count(),
        }
        
        # Процент посещаемости
        if stats['total'] > 0:
            stats['attendance_rate'] = round(
                (stats['present'] + stats['late']) / stats['total'] * 100, 2
            )
        else:
            stats['attendance_rate'] = 0

        return Response(stats)


# ==================== MENTOR ATTENDANCE VIEWS ====================

import uuid
import hashlib
from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import generics, filters
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Avg
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from people.models import Mentor


# ---------- Manager: List & Stats ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Список посещений менторов',
    description='Получение списка всех посещений менторов с фильтрацией',
    parameters=[
        OpenApiParameter('mentor', OpenApiTypes.UUID, description='ID ментора'),
        OpenApiParameter('visit_date', OpenApiTypes.DATE, description='Дата посещения'),
        OpenApiParameter('visit_date__gte', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('visit_date__lte', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('has_check_in', OpenApiTypes.BOOL, description='Отмечен приход'),
        OpenApiParameter('has_check_out', OpenApiTypes.BOOL, description='Отмечен уход'),
        OpenApiParameter('is_archived', OpenApiTypes.BOOL, description='В архиве'),
        OpenApiParameter('is_cancelled', OpenApiTypes.BOOL, description='Отменено'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-visit_date, -check_in)'),
    ],
    responses={200: MentorAttendanceListSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class MentorAttendanceListView(generics.ListAPIView):
    """Список посещений менторов (для менеджеров)"""
    serializer_class = MentorAttendanceListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = AttendancePagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['mentor', 'visit_date']
    ordering_fields = ['visit_date', 'check_in', 'check_out']
    ordering = ['-visit_date', '-check_in']

    def get_queryset(self):
        queryset = MentorAttendance.objects.select_related('mentor', 'cancelled_by').all()

        # По умолчанию скрываем архивные, если не запрошены явно
        is_archived_param = self.request.query_params.get('is_archived')
        if is_archived_param is None:
            queryset = queryset.filter(is_archived=False)
        elif is_archived_param == 'true':
            queryset = queryset.filter(is_archived=True)

        # Фильтры по диапазону дат
        date_gte = self.request.query_params.get('visit_date__gte')
        date_lte = self.request.query_params.get('visit_date__lte')
        if date_gte:
            queryset = queryset.filter(visit_date__gte=date_gte)
        if date_lte:
            queryset = queryset.filter(visit_date__lte=date_lte)

        # Фильтр: отмечен приход/уход
        has_check_in = self.request.query_params.get('has_check_in')
        if has_check_in == 'true':
            queryset = queryset.filter(check_in__isnull=False)
        elif has_check_in == 'false':
            queryset = queryset.filter(check_in__isnull=True)

        has_check_out = self.request.query_params.get('has_check_out')
        if has_check_out == 'true':
            queryset = queryset.filter(check_out__isnull=False)
        elif has_check_out == 'false':
            queryset = queryset.filter(check_out__isnull=True)

        # Фильтр: отменённые
        is_cancelled_param = self.request.query_params.get('is_cancelled')
        if is_cancelled_param == 'true':
            queryset = queryset.filter(cancelled_by__isnull=False)
        elif is_cancelled_param == 'false':
            queryset = queryset.filter(cancelled_by__isnull=True)

        return queryset


@extend_schema(
    tags=['mentor-attendance'],
    summary='Статистика посещений менторов',
    description='Статистика по посещениям менторов за период',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от', required=True),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до', required=True),
        OpenApiParameter('mentor', OpenApiTypes.UUID, description='ID ментора (опционально)'),
    ],
    responses={200: MentorAttendanceStatsSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class MentorAttendanceStatsView(APIView):
    """Статистика посещений менторов"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        mentor_id = request.query_params.get('mentor')

        if not all([date_from, date_to]):
            return Response(
                {'detail': 'Необходимо указать date_from и date_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = MentorAttendance.objects.filter(
            visit_date__gte=date_from,
            visit_date__lte=date_to
        )

        if mentor_id:
            queryset = queryset.filter(mentor_id=mentor_id)

        # Группировка по ментору
        mentor_ids = queryset.values_list('mentor_id', flat=True).distinct()
        stats = []

        for mid in mentor_ids:
            mentor_qs = queryset.filter(mentor_id=mid)
            mentor = Mentor.objects.get(id=mid)

            durations = []
            for att in mentor_qs:
                if att.work_duration_minutes is not None:
                    durations.append(att.work_duration_minutes)

            stats.append({
                'mentor_id': str(mid),
                'mentor_name': mentor.full_name,
                'total_days': mentor_qs.count(),
                'total_check_ins': mentor_qs.filter(check_in__isnull=False).count(),
                'total_check_outs': mentor_qs.filter(check_out__isnull=False).count(),
                'avg_work_duration_minutes': round(sum(durations) / len(durations), 1) if durations else None,
                'total_work_duration_minutes': sum(durations) if durations else None,
            })

        return Response(stats)


# ---------- Manager: Cancel & Archive ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Отменить посещение (директор/админ)',
    description='Отметить посещение как отменённое. Только director/admin.',
    request=MentorAttendanceCancelSerializer,
    responses={200: MentorAttendanceDetailSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class MentorAttendanceCancelView(APIView):
    """Отмена посещения (только director/admin)"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        user = request.user

        # Только director/admin
        if user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только руководитель или администратор могут отменять посещения'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            attendance = MentorAttendance.objects.select_related('mentor').get(id=id)
        except MentorAttendance.DoesNotExist:
            return Response(
                {'detail': 'Посещение не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        if attendance.is_cancelled:
            return Response(
                {'detail': 'Посещение уже отменено'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = MentorAttendanceCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        attendance.cancelled_by = user
        attendance.cancelled_at = timezone.now()
        attendance.cancellation_note = serializer.validated_data.get('cancellation_note', '')
        attendance.save(update_fields=['cancelled_by', 'cancelled_at', 'cancellation_note', 'updated_at'])

        response_serializer = MentorAttendanceDetailSerializer(attendance)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['mentor-attendance'],
    summary='Архивировать/разархивировать посещение',
    description='Скрыть посещение в архив или вернуть обратно. manager/director/admin.',
    request=MentorAttendanceArchiveSerializer,
    responses={200: MentorAttendanceDetailSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class MentorAttendanceArchiveView(APIView):
    """Архивация посещения (manager/director/admin)"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        user = request.user

        # manager/director/admin
        if user.role not in [User.Role.MANAGER, User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только менеджеры и руководители могут архивировать посещения'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            attendance = MentorAttendance.objects.select_related('mentor').get(id=id)
        except MentorAttendance.DoesNotExist:
            return Response(
                {'detail': 'Посещение не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        attendance.is_archived = not attendance.is_archived
        attendance.save(update_fields=['is_archived', 'updated_at'])

        response_serializer = MentorAttendanceDetailSerializer(attendance)
        return Response({
            'detail': 'Посещение в архиве' if attendance.is_archived else 'Посещение восстановлено',
            'attendance': response_serializer.data
        }, status=status.HTTP_200_OK)


# ---------- Users & Attendance endpoints ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Все пользователи с ролями и mentor_profile',
    description='Получить список всех пользователей с их ролями и привязанными профилями менторов',
    parameters=[
        OpenApiParameter('role', OpenApiTypes.STR, description='Фильтр по роли (manager/mentor/director/admin)'),
        OpenApiParameter('has_mentor_profile', OpenApiTypes.BOOL, description='Только с mentor_profile'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-date_joined, last_name, role)'),
    ],
    responses={200: UserWithRoleSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class UsersWithRolesView(generics.ListAPIView):
    """Список всех пользователей с ролями"""
    serializer_class = UserWithRoleSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['date_joined', 'last_name', 'role']
    ordering = ['last_name']

    def get_queryset(self):
        queryset = User.objects.select_related('mentor_profile').all()

        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)

        has_mentor = self.request.query_params.get('has_mentor_profile')
        if has_mentor == 'true':
            queryset = queryset.filter(mentor_profile__isnull=False)
        elif has_mentor == 'false':
            queryset = queryset.filter(mentor_profile__isnull=True)

        return queryset


@extend_schema(
    tags=['mentor-attendance'],
    summary='Приходы/уходы конкретного пользователя',
    description='Получить все посещения через mentor_profile пользователя',
    parameters=[
        OpenApiParameter('visit_date__gte', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('visit_date__lte', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('include_archived', OpenApiTypes.BOOL, description='Включить архивные'),
    ],
    responses={200: UserAttendanceSerializer(many=True), 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class UserAttendancesView(generics.ListAPIView):
    """Приходы/уходы конкретного пользователя"""
    serializer_class = UserAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs['user_id']

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return MentorAttendance.objects.none()

        if not user.mentor_profile:
            return MentorAttendance.objects.none()

        queryset = MentorAttendance.objects.filter(
            mentor=user.mentor_profile
        ).select_related('mentor').order_by('-visit_date', '-check_in')

        # По умолчанию скрываем архивные
        include_archived = self.request.query_params.get('include_archived')
        if include_archived != 'true':
            queryset = queryset.filter(is_archived=False)

        # Фильтры по датам
        date_gte = self.request.query_params.get('visit_date__gte')
        date_lte = self.request.query_params.get('visit_date__lte')
        if date_gte:
            queryset = queryset.filter(visit_date__gte=date_gte)
        if date_lte:
            queryset = queryset.filter(visit_date__lte=date_lte)

        return queryset


@extend_schema(
    tags=['mentor-attendance'],
    summary='Посещения за сегодня',
    description='Кто и когда отмечал приход/уход сегодня',
    responses={200: TodayAttendanceSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class TodayAttendancesView(generics.ListAPIView):
    """Посещения за сегодня"""
    serializer_class = TodayAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        today = timezone.localdate()
        return MentorAttendance.objects.filter(
            visit_date=today
        ).select_related('mentor', 'cancelled_by').order_by('-check_in')


# ---------- Mentor: QR Token & Check-in/out ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Создать QR-код для ментора (менеджер)',
    description='Менеджер создаёт одноразовый QR-токен для конкретного ментора. '
                'Токен действует 10 минут. Ментор сканирует QR со своего устройства.',
    request=MentorQRTokenCreateSerializer,
    responses={201: MentorQRTokenSerializer, 400: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT}
)
class MentorQRTokenCreateView(generics.CreateAPIView):
    """Создание QR-токена для ментора (только менеджеры и выше)"""
    serializer_class = MentorQRTokenSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user

        # Только менеджеры и выше
        allowed_roles = [User.Role.MANAGER, User.Role.DIRECTOR, User.Role.ADMIN]
        if user.role not in allowed_roles:
            return Response(
                {'detail': 'Только менеджеры и руководители могут создавать QR-коды'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Получаем mentor_id из тела запроса
        mentor_id = request.data.get('mentor_id')
        if not mentor_id:
            return Response(
                {'detail': 'Необходимо указать mentor_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            mentor = Mentor.objects.get(id=mentor_id)
        except Mentor.DoesNotExist:
            return Response(
                {'detail': 'Ментор не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Создаём новый токен (срок 10 минут)
        token_value = uuid.uuid4().hex
        expires_at = timezone.now() + timedelta(minutes=10)

        token = MentorQRToken.objects.create(
            mentor=mentor,
            token=token_value,
            expires_at=expires_at
        )

        serializer = MentorQRTokenSerializer(token, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['mentor-attendance'],
    summary='Сканирование QR-кода (приход/уход)',
    description='Эндпоинт с авторизацией. Проверяет, что пользователь привязан к ментору из QR. '
                'Запоминает модель устройства при первом сканировании. '
                'Первый скан = приход, второй = уход. Один день = один приход + один уход. '
                'Если устройство отличается от прихода — ставится флаг предупреждения.',
    responses={200: MentorAttendanceDetailSerializer, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class MentorQRScanView(APIView):
    """Сканирование QR-кода ментора (с авторизацией)"""
    permission_classes = [IsAuthenticated]

    def get(self, request, token):
        user = request.user

        # Проверяем, что у пользователя есть mentor_profile
        if not user.mentor_profile:
            return Response(
                {'detail': 'У вашего аккаунта нет привязанного профиля ментора'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Находим токен
        try:
            qr_token = MentorQRToken.objects.select_related('mentor').get(token=token)
        except MentorQRToken.DoesNotExist:
            return Response(
                {'detail': 'QR-код не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Проверяем, что QR создан для этого ментора
        if qr_token.mentor != user.mentor_profile:
            return Response(
                {'detail': f'Этот QR-код предназначен для другого ментора: {qr_token.mentor.full_name}'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Проверяем валидность токена
        if qr_token.is_used:
            return Response(
                {'detail': 'QR-код уже использован'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if qr_token.is_expired:
            return Response(
                {'detail': 'QR-код истёк'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Определяем устройство: fingerprint (хэш UA) и модель
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        device_fp = hashlib.sha256(user_agent.encode()).hexdigest()[:32]
        device_model = self._extract_device_model(user_agent)

        # Если это первое сканирование — запоминаем устройство
        if not qr_token.device_fingerprint:
            qr_token.device_fingerprint = device_fp
            qr_token.save(update_fields=['device_fingerprint'])
        elif qr_token.device_fingerprint != device_fp:
            return Response(
                {'detail': 'QR-код привязан к другому устройству'},
                status=status.HTTP_400_BAD_REQUEST
            )

        mentor = qr_token.mentor
        today = timezone.localdate()

        # Проверяем, есть ли уже запись за сегодня
        attendance, created = MentorAttendance.objects.get_or_create(
            mentor=mentor,
            visit_date=today
        )

        # Определяем: приход или уход
        if attendance.check_in is None:
            # Отмечаем приход
            attendance.check_in = timezone.now()
            attendance.device_fingerprint = device_fp
            attendance.device_model = device_model
            attendance.save(update_fields=['check_in', 'device_fingerprint', 'device_model', 'updated_at'])
            action = 'check_in'
        elif attendance.check_out is None:
            # Отмечаем уход
            # Проверяем устройство
            is_different_device = False
            if attendance.device_fingerprint and attendance.device_fingerprint != device_fp:
                # Не блокируем, но ставим предупреждение
                is_different_device = True

            attendance.check_out = timezone.now()
            attendance.is_from_different_device = is_different_device
            attendance.save(update_fields=['check_out', 'is_from_different_device', 'updated_at'])
            action = 'check_out'
        else:
            return Response(
                {'detail': 'Вы уже отметили приход и уход сегодня'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Помечаем токен как использованный
        qr_token.is_used = True
        qr_token.used_at = timezone.now()
        qr_token.save(update_fields=['is_used', 'used_at'])

        serializer = MentorAttendanceDetailSerializer(attendance)
        return Response({
            'action': action,
            'attendance': serializer.data,
            'warning': 'Посещение отмечено с другого устройства' if attendance.is_from_different_device else None,
        }, status=status.HTTP_200_OK)

    def _extract_device_model(self, user_agent):
        """Пытается извлечь модель устройства из User-Agent"""
        ua = user_agent.lower()

        # iOS устройства
        if 'iphone' in ua:
            # Попробуем найти версию
            import re
            match = re.search(r'iPhone[;\s]*(\d+[,_]\d+)?', user_agent, re.IGNORECASE)
            if match:
                return f"iPhone ({match.group(0)})"
            return 'iPhone'

        if 'ipad' in ua:
            return 'iPad'

        # Android устройства
        if 'android' in ua:
            # Попробуем найти модель
            import re
            # Паттерны для популярных моделей
            patterns = [
                r'(SM-[A-Z]\d+[A-Z]?)',       # Samsung
                r'(Pixel\s*\d+[a-z]?)',       # Google Pixel
                r'(Mi|Redmi)\s*[\dA-Z]+',     # Xiaomi
                r'(HUAWEI|Nova)\s*[\dA-Z]+',  # Huawei
                r'(iPhone|iPad|SM-\w+|Pixel\s*\d+|Mi\s*\d+|Redmi\s*\w+|HUAWEI\s*\w+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, user_agent, re.IGNORECASE)
                if match:
                    return match.group(0)
            return 'Android'

        # Windows
        if 'windows' in ua:
            return 'Windows PC'

        # macOS
        if 'macintosh' in ua or 'mac os' in ua:
            return 'Mac'

        # Linux
        if 'linux' in ua:
            return 'Linux PC'

        return 'Не определено'
