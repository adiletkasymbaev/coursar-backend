from rest_framework import status, generics, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from attendance.models import Attendance
from attendance.serializers import (
    AttendanceListSerializer,
    AttendanceCreateSerializer,
    AttendanceUpdateSerializer,
    AttendanceBulkCreateSerializer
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
