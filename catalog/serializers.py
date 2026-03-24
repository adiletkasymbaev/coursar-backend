from rest_framework import serializers
from catalog.models import Course, Room


# ==================== COURSE SERIALIZERS ====================

class CourseListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка курсов"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    groups_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'category', 'category_display',
            'default_price', 'duration_months', 'is_active', 'groups_count'
        ]
        read_only_fields = fields


class CourseCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания курса"""

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'category', 'default_price',
            'duration_months', 'is_active'
        ]

    def validate_default_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Цена должна быть больше 0")
        return value

    def validate_duration_months(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Длительность должна быть больше 0")
        return value


class CourseUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления курса"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'category', 'category_display',
            'default_price', 'duration_months', 'is_active'
        ]
        read_only_fields = ['id']

    def validate_default_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Цена должна быть больше 0")
        return value

    def validate_duration_months(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Длительность должна быть больше 0")
        return value


class CourseDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о курсе"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    groups_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'category', 'category_display',
            'default_price', 'duration_months', 'is_active', 'groups_count'
        ]
        read_only_fields = fields


# ==================== ROOM SERIALIZERS ====================

class RoomListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка аудиторий"""
    groups_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Room
        fields = ['id', 'name', 'capacity', 'is_active', 'groups_count']
        read_only_fields = fields


class RoomCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания аудитории"""

    class Meta:
        model = Room
        fields = ['id', 'name', 'capacity', 'is_active']

    def validate_capacity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Вместимость должна быть больше 0")
        if value > 100:
            raise serializers.ValidationError("Вместимость не может превышать 100")
        return value


class RoomUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления аудитории"""

    class Meta:
        model = Room
        fields = ['id', 'name', 'capacity', 'is_active']
        read_only_fields = ['id']

    def validate_capacity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Вместимость должна быть больше 0")
        if value > 100:
            raise serializers.ValidationError("Вместимость не может превышать 100")
        return value


class RoomDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации об аудитории"""
    groups_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Room
        fields = ['id', 'name', 'capacity', 'is_active', 'groups_count']
        read_only_fields = fields
