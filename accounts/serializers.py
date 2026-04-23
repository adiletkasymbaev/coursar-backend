from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from people.models import Mentor

User = get_user_model()


class UserListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка пользователей"""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    full_name = serializers.SerializerMethodField()
    has_mentor_profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'has_mentor_profile', 'full_name',
            'date_joined', 'is_active'
        ]
        read_only_fields = ['id', 'date_joined']

    def get_full_name(self, obj) -> str:
        return obj.get_full_name()

    def get_has_mentor_profile(self, obj) -> bool:
        return hasattr(obj, 'mentor_profile') and obj.mentor_profile is not None


class MentorSerializer(serializers.ModelSerializer):
    """Сериализатор профиля ментора"""
    class Meta:
        model = Mentor
        fields = ['id', 'full_name', 'phone', 'specializations', 'is_active']
        read_only_fields = ['id']


class UserDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о пользователе"""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    mentor_profile = MentorSerializer(read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'mentor_profile', 'full_name',
            'date_joined', 'is_active', 'last_login'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']

    def get_full_name(self, obj) -> str:
        return obj.get_full_name()


class UserCreateUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления пользователя"""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    mentor_profile = serializers.UUIDField(required=False, allow_null=True)
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'mentor_profile', 'password',
            'is_active'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login', 'role_display']

    def get_full_name(self, obj) -> str:
        return obj.get_full_name()

    def validate_username(self, value):
        """Проверка уникальности username"""
        # При обновлении исключаем текущего пользователя
        if self.instance:
            if User.objects.exclude(pk=self.instance.pk).filter(username=value).exists():
                raise serializers.ValidationError("Пользователь с таким именем уже существует")
        else:
            # При создании проверяем на существование
            if User.objects.filter(username=value).exists():
                raise serializers.ValidationError("Пользователь с таким именем уже существует")
        return value

    def validate_email(self, value):
        """Проверка уникальности email"""
        # При обновлении исключаем текущего пользователя
        if self.instance:
            if User.objects.exclude(pk=self.instance.pk).filter(email=value).exists():
                raise serializers.ValidationError("Пользователь с таким email уже существует")
        else:
            # При создании проверяем на существование
            if User.objects.filter(email=value).exists():
                raise serializers.ValidationError("Пользователь с таким email уже существует")
        return value

    def validate_mentor_profile(self, value):
        """Проверка существования ментора"""
        if value is None:
            return None
        try:
            mentor = Mentor.objects.get(id=value)
            # Проверяем, не привязан ли уже ментор к другому пользователю
            if hasattr(mentor, 'django_user') and mentor.django_user is not None:
                raise serializers.ValidationError("Этот ментор уже привязан к другому пользователю")
            return value
        except Mentor.DoesNotExist:
            raise serializers.ValidationError("Ментор с таким ID не существует")

    def create(self, validated_data):
        """Создание пользователя с паролем"""
        password = validated_data.pop('password', None)
        mentor_profile = validated_data.pop('mentor_profile', None)
        
        user = User(**validated_data)
        if password:
            user.set_password(password)
        if mentor_profile:
            user.mentor_profile_id = mentor_profile
        user.save()
        return user

    def update(self, instance, validated_data):
        """Обновление пользователя"""
        password = validated_data.pop('password', None)
        mentor_profile = validated_data.pop('mentor_profile', None)
        
        # Обновляем поля
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Обновляем пароль если указан
        if password:
            instance.set_password(password)
        
        # Обновляем mentor_profile
        if mentor_profile is not None:
            instance.mentor_profile_id = mentor_profile
        
        instance.save()
        return instance


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор пользователя (базовый)"""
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
