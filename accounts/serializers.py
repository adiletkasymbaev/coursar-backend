from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from people.models import Mentor

User = get_user_model()


class MentorSerializer(serializers.ModelSerializer):
    """Сериализатор профиля ментора"""
    class Meta:
        model = Mentor
        fields = ['id', 'full_name', 'phone', 'specializations', 'is_active']
        read_only_fields = ['id']


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор пользователя"""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    mentor_profile = MentorSerializer(read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'mentor_profile', 'full_name',
            'date_joined', 'is_active'
        ]
        read_only_fields = [
            'id', 'username', 'date_joined', 'is_active',
            'role', 'role_display', 'mentor_profile'
        ]

    def get_full_name(self, obj) -> str:
        return obj.get_full_name()


class LoginRequestSerializer(serializers.Serializer):
    """Сериализатор для запроса логина"""
    username = serializers.CharField()
    password = serializers.CharField(style={'input_type': 'password'})


class LoginSerializer(TokenObtainPairSerializer):
    """Сериализатор логина с данными пользователя"""
    
    def validate(self, attrs):
        data = super().validate(attrs)
        data.update({
            'user': UserSerializer(self.user).data
        })
        return data


class LoginResponseSerializer(serializers.Serializer):
    """Ответ на успешный логин"""
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer(read_only=True)


class ProfileSerializer(serializers.ModelSerializer):
    """Сериализатор профиля для чтения"""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    mentor_profile = MentorSerializer(read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'mentor_profile', 'full_name',
            'date_joined', 'is_active'
        ]
        read_only_fields = fields

    def get_full_name(self, obj) -> str:
        return obj.get_full_name()


class ChangeNameRequestSerializer(serializers.Serializer):
    """Сериализатор для запроса изменения имени"""
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    middle_name = serializers.CharField(max_length=100, required=False, allow_blank=True)


class ChangeNameSerializer(serializers.Serializer):
    """Сериализатор для изменения имени и фамилии"""
    first_name = serializers.CharField(max_length=100, required=True)
    last_name = serializers.CharField(max_length=100, required=True)
    middle_name = serializers.CharField(max_length=100, required=False, allow_blank=True)


class ChangePasswordRequestSerializer(serializers.Serializer):
    """Сериализатор для запроса изменения пароля"""
    current_password = serializers.CharField()
    new_password = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    """Сериализатор для изменения пароля"""
    current_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Текущий пароль неверен")
        return value

    def validate_new_password(self, value):
        from django.contrib.auth.password_validation import validate_password
        validate_password(value)
        return value


class LogoutRequestSerializer(serializers.Serializer):
    """Сериализатор для запроса выхода"""
    refresh = serializers.CharField()


class LogoutSerializer(serializers.Serializer):
    """Сериализатор для выхода"""
    refresh = serializers.CharField(write_only=True)
