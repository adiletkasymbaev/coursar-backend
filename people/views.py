from rest_framework import status, filters, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, BasePermission
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample, OpenApiTypes
from drf_spectacular.types import OpenApiTypes

from people.models import Student, Mentor
from people.serializers import (
    StudentListSerializer, StudentCreateSerializer,
    StudentDetailSerializer, StudentUpdateSerializer,
    StudentFinancialStatsSerializer,
    MentorListSerializer, MentorCreateSerializer,
    MentorDetailSerializer, MentorUpdateSerializer
)


class IsDirector(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'director'


class StandardPagination(PageNumberPagination):
    """Стандартная пагинация"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== STUDENT VIEWS ====================

@extend_schema(
    tags=['people'],
    summary='Список студентов',
    description='Получение списка всех студентов с фильтрацией и пагинацией',
    parameters=[
        OpenApiParameter('source', OpenApiTypes.STR, description='Источник (instagram/recommendation/signage/website/other)'),
        OpenApiParameter('search', OpenApiTypes.STR, description='Поиск по ФИО или телефону'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-created_at, last_name, first_name)'),
    ],
    responses={
        200: StudentListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class StudentListView(generics.ListAPIView):
    """Список студентов с фильтрацией"""
    serializer_class = StudentListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['source']
    search_fields = ['last_name', 'first_name', 'middle_name', 'phone']
    ordering_fields = ['created_at', 'last_name', 'first_name']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = Student.objects.select_related('created_by').all()
        if self.request.user.role == 'mentor' and self.request.user.mentor_profile:
            queryset = queryset.filter(
                enrollments__group__mentor=self.request.user.mentor_profile
            ).distinct()
        return queryset


@extend_schema(
    tags=['people'],
    summary='Создание студента',
    description='Создание нового студента',
    request=StudentCreateSerializer,
    responses={
        201: StudentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Создание студента',
            value={
                'last_name': 'Иванов',
                'first_name': 'Иван',
                'middle_name': 'Иванович',
                'phone': '+996555123456',
                'parent_phone': '+996700123456',
                'birth_date': '2000-05-15',
                'source': 'instagram',
                'comment': 'Хочет изучать Python'
            },
            status_codes=[201]
        )
    ]
)
class StudentCreateView(generics.CreateAPIView):
    """Создание студента"""
    serializer_class = StudentCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema(
    tags=['people'],
    summary='Детальная информация о студенте',
    description='Получение полной информации о студенте',
    responses={
        200: StudentDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class StudentDetailView(generics.RetrieveAPIView):
    """Детальная информация о студенте"""
    serializer_class = StudentDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.select_related('created_by').all()


@extend_schema(
    tags=['people'],
    summary='Обновление студента',
    description='Обновление существующего студента',
    request=StudentUpdateSerializer,
    responses={
        200: StudentDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class StudentUpdateView(generics.UpdateAPIView):
    """Обновление студента"""
    serializer_class = StudentUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()


@extend_schema(
    tags=['people'],
    summary='Удаление студента',
    description='Удаление студента (только если нет зачислений)',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class StudentDeleteView(generics.DestroyAPIView):
    """Удаление студента"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()

    def perform_destroy(self, instance):
        if instance.enrollments.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить студента с активными зачислениями'
            })
        instance.delete()


@extend_schema(
    tags=['people'],
    summary='Финансовая статистика студента',
    description='Получение полной финансовой статистики студента: счета, оплаты, баланс, просрочки',
    responses={
        200: StudentFinancialStatsSerializer,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Финансовая статистика',
            value={
                'total_invoiced': 15000,
                'total_paid': 10000,
                'balance': 5000,
                'is_overdue': True,
                'overdue_since': '2024-02-10',
                'overdue_days': 43,
                'overdue_amount': 5000,
                'total_pending': 8000,
                'overdue_invoices_count': 2,
                'active_enrollments_count': 1
            },
            status_codes=[200]
        )
    ]
)
class StudentFinancialStatsView(generics.RetrieveAPIView):
    """Финансовая статистика студента"""
    serializer_class = StudentFinancialStatsSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()

    def retrieve(self, request, *args, **kwargs):
        student = self.get_object()
        stats = student.get_financial_stats()
        serializer = self.get_serializer(stats)
        return Response(serializer.data)


# ==================== MENTOR VIEWS ====================

@extend_schema(
    tags=['people'],
    summary='Список менторов',
    description='Получение списка всех менторов с фильтрацией',
    parameters=[
        OpenApiParameter('is_active', OpenApiTypes.BOOL, description='Только активные менторы'),
        OpenApiParameter('search', OpenApiTypes.STR, description='Поиск по имени или телефону'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-full_name, full_name)'),
    ],
    responses={
        200: MentorListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class MentorListView(generics.ListAPIView):
    """Список менторов с фильтрацией"""
    serializer_class = MentorListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['full_name', 'phone']
    ordering_fields = ['full_name']
    ordering = ['full_name']

    def get_queryset(self):
        return Mentor.objects.all()


@extend_schema(
    tags=['people'],
    summary='Создание ментора',
    description='Создание нового ментора',
    request=MentorCreateSerializer,
    responses={
        201: MentorDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Создание ментора',
            value={
                'full_name': 'Алексей Менторов',
                'phone': '+996700654321',
                'specializations': ['Python', 'Django', 'PostgreSQL'],
                'is_active': True
            },
            status_codes=[201]
        )
    ]
)
class MentorCreateView(generics.CreateAPIView):
    """Создание ментора"""
    serializer_class = MentorCreateSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(
    tags=['people'],
    summary='Детальная информация о менторе',
    description='Получение полной информации о менторе',
    responses={
        200: MentorDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class MentorDetailView(generics.RetrieveAPIView):
    """Детальная информация о менторе"""
    serializer_class = MentorDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Mentor.objects.all()


@extend_schema(
    tags=['people'],
    summary='Обновление ментора',
    description='Обновление существующего ментора',
    request=MentorUpdateSerializer,
    responses={
        200: MentorDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class MentorUpdateView(generics.UpdateAPIView):
    """Обновление ментора"""
    serializer_class = MentorUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Mentor.objects.all()


@extend_schema(
    tags=['people'],
    summary='Удаление ментора',
    description='Удаление ментора (только если нет групп)',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class MentorDeleteView(generics.DestroyAPIView):
    """Удаление ментора"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Mentor.objects.all()

    def perform_destroy(self, instance):
        if instance.group_set.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить ментора с активными группами'
            })
        instance.delete()


@extend_schema(
    tags=['people'],
    summary='Учётные данные ментора (только для директора)',
    description='Получение логина и пароля ментора. Доступно только для роли director.',
    responses={
        200: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class MentorCredentialsView(generics.RetrieveAPIView):
    """Учётные данные ментора (только для директора)"""
    permission_classes = [IsAuthenticated, IsDirector]
    lookup_field = 'id'

    def get_queryset(self):
        return Mentor.objects.all()

    def retrieve(self, request, *args, **kwargs):
        mentor = self.get_object()
        user = getattr(mentor, 'django_user', None)
        if not user:
            return Response(
                {'detail': 'У ментора нет учётной записи'},
                status=status.HTTP_404_NOT_FOUND
            )
        return Response({
            'username': user.username,
            'password': mentor.generated_password,
            'full_name': mentor.full_name,
        })


@extend_schema(
    tags=['people'],
    summary='Учётные данные ученика (только для директора)',
    description='Получение логина и пароля ученика. Доступно только для роли director.',
    responses={
        200: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class StudentCredentialsView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsDirector]
    lookup_field = 'id'

    def get_queryset(self):
        return Student.objects.all()

    def retrieve(self, request, *args, **kwargs):
        student = self.get_object()
        user = getattr(student, 'django_user', None)
        if not user:
            return Response(
                {'detail': 'У ученика нет учётной записи'},
                status=status.HTTP_404_NOT_FOUND
            )
        return Response({
            'username': user.username,
            'password': student.generated_password,
            'full_name': f"{student.last_name} {student.first_name}",
        })
