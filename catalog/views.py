from rest_framework import status, filters, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from catalog.models import Course, Room
from catalog.serializers import (
    CourseListSerializer, CourseCreateSerializer,
    CourseUpdateSerializer, CourseDetailSerializer,
    RoomListSerializer, RoomCreateSerializer,
    RoomUpdateSerializer, RoomDetailSerializer
)
from accounts.models import User


class StandardPagination(PageNumberPagination):
    """Стандартная пагинация"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== COURSE VIEWS ====================

@extend_schema(
    tags=['catalog'],
    summary='Список курсов',
    description='Получение списка всех курсов с фильтрацией и пагинацией',
    parameters=[
        OpenApiParameter('category', OpenApiTypes.STR, description='Категория (it/kids/language/other)'),
        OpenApiParameter('is_active', OpenApiTypes.BOOL, description='Только активные курсы'),
        OpenApiParameter('search', OpenApiTypes.STR, description='Поиск по названию'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-name, name, -default_price, default_price)'),
    ],
    responses={
        200: CourseListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class CourseListView(generics.ListAPIView):
    """Список курсов с фильтрацией"""
    serializer_class = CourseListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'is_active']
    search_fields = ['name']
    ordering_fields = ['name', 'default_price', 'duration_months']
    ordering = ['name']

    def get_queryset(self):
        return Course.objects.annotate(
            groups_count=models.Count('group')
        ).all()


@extend_schema(
    tags=['catalog'],
    summary='Создание курса',
    description='Создание нового курса',
    request=CourseCreateSerializer,
    responses={
        201: CourseDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'IT курс',
            value={
                'name': 'Python Developer',
                'category': 'it',
                'default_price': 5000,
                'duration_months': 6,
                'is_active': True
            },
            status_codes=[201]
        )
    ]
)
class CourseCreateView(generics.CreateAPIView):
    """Создание курса"""
    serializer_class = CourseCreateSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CourseCreateSerializer
        return CourseListSerializer


@extend_schema(
    tags=['catalog'],
    summary='Детальная информация о курсе',
    description='Получение полной информации о курсе',
    responses={
        200: CourseDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class CourseDetailView(generics.RetrieveAPIView):
    """Детальная информация о курсе"""
    serializer_class = CourseDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Course.objects.annotate(
            groups_count=models.Count('group')
        ).all()


@extend_schema(
    tags=['catalog'],
    summary='Обновление курса',
    description='Полное или частичное обновление курса',
    request=CourseUpdateSerializer,
    responses={
        200: CourseDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class CourseUpdateView(generics.UpdateAPIView):
    """Обновление курса"""
    serializer_class = CourseUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Course.objects.all()


@extend_schema(
    tags=['catalog'],
    summary='Удаление курса',
    description='Удаление курса (только если нет связанных групп)',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class CourseDeleteView(generics.DestroyAPIView):
    """Удаление курса"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Course.objects.all()

    def perform_destroy(self, instance):
        if instance.group_set.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить курс с активными группами'
            })
        instance.delete()


# ==================== ROOM VIEWS ====================

@extend_schema(
    tags=['catalog'],
    summary='Список аудиторий',
    description='Получение списка всех аудиторий с фильтрацией',
    parameters=[
        OpenApiParameter('is_active', OpenApiTypes.BOOL, description='Только активные аудитории'),
        OpenApiParameter('capacity_min', OpenApiTypes.INT, description='Минимальная вместимость'),
        OpenApiParameter('capacity_max', OpenApiTypes.INT, description='Максимальная вместимость'),
        OpenApiParameter('search', OpenApiTypes.STR, description='Поиск по названию'),
    ],
    responses={
        200: RoomListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class RoomListView(generics.ListAPIView):
    """Список аудиторий с фильтрацией"""
    serializer_class = RoomListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = ['name']
    ordering_fields = ['name', 'capacity']
    ordering = ['name']

    def get_queryset(self):
        queryset = Room.objects.annotate(
            groups_count=models.Count('group')
        ).all()

        # Фильтрация по вместимости
        capacity_min = self.request.query_params.get('capacity_min')
        capacity_max = self.request.query_params.get('capacity_max')

        if capacity_min:
            queryset = queryset.filter(capacity__gte=int(capacity_min))
        if capacity_max:
            queryset = queryset.filter(capacity__lte=int(capacity_max))

        return queryset


@extend_schema(
    tags=['catalog'],
    summary='Создание аудитории',
    description='Создание новой аудитории',
    request=RoomCreateSerializer,
    responses={
        201: RoomDetailSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Аудитория',
            value={
                'name': 'Room 101',
                'capacity': 15,
                'is_active': True
            },
            status_codes=[201]
        )
    ]
)
class RoomCreateView(generics.CreateAPIView):
    """Создание аудитории"""
    serializer_class = RoomCreateSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(
    tags=['catalog'],
    summary='Детальная информация об аудитории',
    description='Получение полной информации об аудитории',
    responses={
        200: RoomDetailSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class RoomDetailView(generics.RetrieveAPIView):
    """Детальная информация об аудитории"""
    serializer_class = RoomDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Room.objects.annotate(
            groups_count=models.Count('group')
        ).all()


@extend_schema(
    tags=['catalog'],
    summary='Обновление аудитории',
    description='Полное или частичное обновление аудитории',
    request=RoomUpdateSerializer,
    responses={
        200: RoomDetailSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class RoomUpdateView(generics.UpdateAPIView):
    """Обновление аудитории"""
    serializer_class = RoomUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Room.objects.all()


@extend_schema(
    tags=['catalog'],
    summary='Удаление аудитории',
    description='Удаление аудитории (только если нет связанных групп)',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class RoomDeleteView(generics.DestroyAPIView):
    """Удаление аудитории"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Room.objects.all()

    def perform_destroy(self, instance):
        if instance.group_set.exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'detail': 'Нельзя удалить аудиторию с активными группами'
            })
        instance.delete()
