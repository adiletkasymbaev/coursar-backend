from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from audit.models import ActionLog
from audit.serializers import ActionLogListSerializer, ActionLogDetailSerializer
from accounts.models import User


class StandardPagination(PageNumberPagination):
    """Стандартная пагинация"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


@extend_schema(
    tags=['audit'],
    summary='Список логов действий',
    description='Получение списка всех логов действий с фильтрацией и пагинацией. Доступно только директору и администратору.',
    parameters=[
        OpenApiParameter('user', OpenApiTypes.UUID, description='ID пользователя'),
        OpenApiParameter('action', OpenApiTypes.STR, description='Тип действия'),
        OpenApiParameter('entity_type', OpenApiTypes.STR, description='Тип сущности (Student, Invoice, Payment, etc.)'),
        OpenApiParameter('entity_id', OpenApiTypes.UUID, description='ID сущности'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-created_at, created_at)'),
    ],
    responses={
        200: ActionLogListSerializer(many=True),
        401: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT
    }
)
class ActionLogListView(generics.ListAPIView):
    """Список логов действий с фильтрацией"""
    serializer_class = ActionLogListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['user', 'action', 'entity_type', 'entity_id']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = ActionLog.objects.select_related('user').all()

        # Фильтрация по датам
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)

        return queryset

    def get_permissions(self):
        """Только директор и администратор могут просматривать логи"""
        permissions = super().get_permissions()
        for permission in permissions:
            if isinstance(permission, IsAuthenticated):
                # Дополнительная проверка роли
                if not self.request.user.is_authenticated:
                    return permissions
                
                if self.request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
                    from rest_framework.exceptions import PermissionDenied
                    raise PermissionDenied('Только директор или администратор может просматривать логи действий')
        
        return permissions


@extend_schema(
    tags=['audit'],
    summary='Детальная информация о логе',
    description='Получение полной информации о конкретном логе действий. Доступно только директору и администратору.',
    responses={
        200: ActionLogDetailSerializer,
        401: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class ActionLogDetailView(generics.RetrieveAPIView):
    """Детальная информация о логе действий"""
    serializer_class = ActionLogDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return ActionLog.objects.select_related('user').all()

    def get_permissions(self):
        """Только директор и администратор могут просматривать логи"""
        permissions = super().get_permissions()
        for permission in permissions:
            if isinstance(permission, IsAuthenticated):
                if not self.request.user.is_authenticated:
                    return permissions
                
                if self.request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
                    from rest_framework.exceptions import PermissionDenied
                    raise PermissionDenied('Только директор или администратор может просматривать логи действий')
        
        return permissions
