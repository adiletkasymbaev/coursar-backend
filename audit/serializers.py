from rest_framework import serializers
from audit.models import ActionLog
from accounts.models import User


class ActionLogListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка логов действий"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = ActionLog
        fields = [
            'id', 'user', 'user_name', 'user_username',
            'action', 'action_display',
            'entity_type', 'entity_id',
            'payload', 'created_at'
        ]
        read_only_fields = fields


class ActionLogDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о логе"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_role = serializers.CharField(source='user.role', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)

    class Meta:
        model = ActionLog
        fields = [
            'id', 'user', 'user_name', 'user_email', 'user_role',
            'action', 'action_display',
            'entity_type', 'entity_id',
            'payload', 'created_at'
        ]
        read_only_fields = fields


class ActionLogCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания лога (только для внутреннего использования)"""

    class Meta:
        model = ActionLog
        fields = [
            'user', 'action', 'entity_type', 'entity_id', 'payload'
        ]

    def create(self, validated_data):
        # ActionLog создаётся только через сигналы или напрямую
        # Этот сериализатор для внутреннего использования
        return super().create(validated_data)
