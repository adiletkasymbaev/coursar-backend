from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiTypes

from config.models import Configuration
from config.serializers import (
    ConfigurationSerializer,
    ConfigurationUpdateSerializer,
    SchoolModeLabelsSerializer,
)


@extend_schema(
    tags=['configuration'],
    summary='Получить конфигурацию',
    description='Текущая конфигурация системы',
)
class ConfigurationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        config = Configuration.get_config()
        serializer = ConfigurationSerializer(config)
        return Response(serializer.data)


@extend_schema(
    tags=['configuration'],
    summary='Обновить конфигурацию (руководитель)',
    description='Обновление конфигурации. Только director/admin. При изменении системы оценок происходит конвертация.',
    request=ConfigurationUpdateSerializer,
)
class ConfigurationUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        from accounts.models import User
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только руководитель может изменять конфигурацию'},
                status=status.HTTP_403_FORBIDDEN
            )

        config = Configuration.get_config()
        serializer = ConfigurationUpdateSerializer(config, data=request.data)
        serializer.is_valid(raise_exception=True)
        config = serializer.save()
        return Response(ConfigurationSerializer(config).data)

    def patch(self, request):
        from accounts.models import User
        if request.user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только руководитель может изменять конфигурацию'},
                status=status.HTTP_403_FORBIDDEN
            )

        config = Configuration.get_config()
        serializer = ConfigurationUpdateSerializer(config, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        config = serializer.save()
        return Response(ConfigurationSerializer(config).data)


@extend_schema(
    tags=['configuration'],
    summary='Лейблы для режима школы',
    description='Возвращает лейблы в зависимости от school_mode: ментор/учитель, студент/ученик и т.д.',
)
class SchoolModeLabelsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        config = Configuration.get_config()
        labels_serializer = SchoolModeLabelsSerializer()
        data = labels_serializer.get_labels()
        return Response({
            'school_mode': config.school_mode,
            'labels': data,
        })