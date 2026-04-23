from rest_framework import status, generics, filters, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample, OpenApiRequest
from drf_spectacular.types import OpenApiTypes

from .serializers import (
    LoginRequestSerializer, LoginSerializer, LoginResponseSerializer,
    ProfileSerializer, ChangeNameRequestSerializer,
    ChangePasswordRequestSerializer,
    LogoutRequestSerializer,
    UserSerializer, UserListSerializer, UserDetailSerializer, UserCreateUpdateSerializer
)
from .models import User


@extend_schema(
    tags=['auth'],
    summary='Вход в систему',
    description='Получение JWT токенов (access и refresh) по логину и паролю',
    request=OpenApiRequest(LoginRequestSerializer),
    responses={
        200: LoginResponseSerializer,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Успешный вход',
            value={
                'access': 'eyJ0eXAiOiJKV1QiLCJhbGc...',
                'refresh': 'eyJ0eXAiOiJKV1QiLCJhbGc...',
                'user': {
                    'id': 'uuid',
                    'username': 'john_doe',
                    'email': 'john@example.com',
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'role': 'manager',
                    'role_display': 'Менеджер'
                }
            },
            status_codes=[200]
        ),
        OpenApiExample(
            'Ошибка авторизации',
            value={'detail': 'No active account found with the given credentials'},
            status_codes=[401]
        )
    ]
)
class LoginView(APIView):
    """Вход в систему и получение JWT токенов"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['auth'],
    summary='Обновление access токена',
    description='Получение нового access токена по refresh токену',
    request=OpenApiTypes.OBJECT,
    responses={
        200: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Успешное обновление',
            value={'access': 'eyJ0eXAiOiJKV1QiLCJhbGc...'},
            status_codes=[200]
        ),
        OpenApiExample(
            'Невалидный refresh токен',
            value={'detail': 'Token is invalid or expired'},
            status_codes=[401]
        )
    ]
)
class TokenRefreshView(APIView):
    """Обновление access токена"""
    permission_classes = [AllowAny]

    def post(self, request):
        from rest_framework_simplejwt.serializers import TokenRefreshSerializer
        from rest_framework_simplejwt.exceptions import TokenError
        
        serializer = TokenRefreshSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            return Response(
                {'detail': 'Token is invalid or expired'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['auth'],
    summary='Получение профиля',
    description='Возвращает информацию о текущем авторизованном пользователе',
    responses={
        200: ProfileSerializer,
    },
    examples=[
        OpenApiExample(
            'Профиль пользователя',
            value={
                'id': 'uuid',
                'username': 'john_doe',
                'email': 'john@example.com',
                'first_name': 'John',
                'last_name': 'Doe',
                'role': 'manager',
                'role_display': 'Менеджер',
                'mentor_profile': None,
                'full_name': 'John Doe',
                'date_joined': '2024-01-01T00:00:00Z',
                'is_active': True
            }
        )
    ]
)
class ProfileView(generics.RetrieveAPIView):
    """Получение информации о текущем пользователе"""
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


@extend_schema(
    tags=['auth'],
    summary='Изменение имени и фамилии',
    description='Обновление имени, фамилии и отчества текущего пользователя',
    request=OpenApiRequest(ChangeNameRequestSerializer),
    responses={
        200: ProfileSerializer,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Успешное изменение',
            value={
                'id': 'uuid',
                'username': 'john_doe',
                'email': 'john@example.com',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'role': 'manager',
                'role_display': 'Менеджер'
            },
            status_codes=[200]
        ),
        OpenApiExample(
            'Ошибка валидации',
            value={'first_name': ['Это поле обязательно.']},
            status_codes=[400]
        )
    ]
)
class ChangeNameView(APIView):
    """Изменение имени и фамилии пользователя"""
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = ChangeNameRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        user.first_name = serializer.validated_data['first_name']
        user.last_name = serializer.validated_data['last_name']
        user.middle_name = serializer.validated_data.get('middle_name', '')
        user.save()
        
        return Response(ProfileSerializer(user).data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['auth'],
    summary='Изменение пароля',
    description='Обновление пароля текущего пользователя',
    request=OpenApiRequest(ChangePasswordRequestSerializer),
    responses={
        200: OpenApiTypes.OBJECT,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Успешное изменение',
            value={'detail': 'Пароль успешно изменён'},
            status_codes=[200]
        ),
        OpenApiExample(
            'Неверный текущий пароль',
            value={'current_password': ['Текущий пароль неверен']},
            status_codes=[400]
        )
    ]
)
class ChangePasswordView(APIView):
    """Изменение пароля пользователя"""
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = ChangePasswordRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        # Проверка текущего пароля
        if not user.check_password(serializer.validated_data['current_password']):
            return Response(
                {'current_password': ['Текущий пароль неверен']},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Валидация нового пароля
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        
        try:
            validate_password(serializer.validated_data['new_password'], user)
        except ValidationError as e:
            return Response({'new_password': list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)
        
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        return Response({'detail': 'Пароль успешно изменён'}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['auth'],
    summary='Выход из системы',
    description='Аннулирование refresh токена (выход из системы)',
    request=OpenApiRequest(LogoutRequestSerializer),
    responses={
        200: OpenApiTypes.OBJECT,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Успешный выход',
            value={'detail': 'Вы успешно вышли из системы'},
            status_codes=[200]
        ),
        OpenApiExample(
            'Невалидный токен',
            value={'detail': 'Refresh токен недействителен'},
            status_codes=[400]
        )
    ]
)
class LogoutView(APIView):
    """Выход из системы с аннулированием refresh токена"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            refresh = RefreshToken(request.data.get('refresh'))
            refresh.blacklist()
        except Exception:
            return Response(
                {'detail': 'Refresh токен недействителен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response(
            {'detail': 'Вы успешно вышли из системы'},
            status=status.HTTP_200_OK
        )


@extend_schema(
    tags=['auth'],
    summary='Удаление аккаунта',
    description='Безвозвратное удаление аккаунта текущего пользователя',
    responses={
        204: None,
        400: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Успешное удаление',
            description='Аккаунт успешно удалён',
            status_codes=[204]
        ),
        OpenApiExample(
            'Нельзя удалить единственный аккаунт',
            value={'detail': 'Нельзя удалить единственный активный аккаунт'},
            status_codes=[400]
        )
    ]
)
class DeleteAccountView(APIView):
    """Удаление аккаунта текущего пользователя"""
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        user = request.user
        
        # Проверка: нельзя удалить единственный активный аккаунт
        if User.objects.filter(is_active=True).count() <= 1:
            return Response(
                {'detail': 'Нельзя удалить единственный активный аккаунт'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ==================== USER CRUD ====================

class IsManagerOrAdminOrDirector:
    """Permission: только manager, director, admin"""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role in ['manager', 'director', 'admin']


class UserViewSet(viewsets.ModelViewSet):
    """
    CRUD операции для пользователей.
    
    - list: Список пользователей с фильтрами
    - retrieve: Детальная информация о пользователе
    - create: Создание нового пользователя
    - update: Полное обновление пользователя
    - partial_update: Частичное обновление пользователя
    - destroy: Удаление пользователя
    """
    queryset = User.objects.all()
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['username', 'email', 'date_joined', 'last_login', 'first_name', 'last_name']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return UserListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return UserCreateUpdateSerializer
        return UserDetailSerializer

    def get_permissions(self):
        """
        Разные права для разных действий:
        - list: manager, director, admin
        - retrieve: manager, director, admin (только свой или подчинённых)
        - create: director, admin
        - update/partial_update: director, admin
        - destroy: admin только
        """
        if self.action == 'list':
            permission_classes = [IsAuthenticated, IsManagerOrAdminOrDirector]
        elif self.action == 'retrieve':
            permission_classes = [IsAuthenticated, IsManagerOrAdminOrDirector]
        elif self.action == 'create':
            permission_classes = [IsAuthenticated, IsAdminUser]
        elif self.action in ['update', 'partial_update']:
            permission_classes = [IsAuthenticated, IsAdminUser]
        elif self.action == 'destroy':
            permission_classes = [IsAuthenticated, IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        """
        Фильтрация queryset:
        - role: фильтр по роли
        - has_mentor_profile: true/false
        - is_active: true/false
        """
        queryset = User.objects.select_related('mentor_profile').all()
        
        # Фильтр по роли
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)
        
        # Фильтр по наличию mentor_profile
        has_mentor = self.request.query_params.get('has_mentor_profile')
        if has_mentor == 'true':
            queryset = queryset.filter(mentor_profile__isnull=False)
        elif has_mentor == 'false':
            queryset = queryset.filter(mentor_profile__isnull=True)
        
        # Фильтр по активности
        is_active = self.request.query_params.get('is_active')
        if is_active == 'true':
            queryset = queryset.filter(is_active=True)
        elif is_active == 'false':
            queryset = queryset.filter(is_active=False)
        
        return queryset

    @extend_schema(
        tags=['users'],
        summary='Список пользователей',
        description='Получение списка всех пользователей с фильтрами и поиском',
        parameters=[
            OpenApiParameter('role', str, description='Фильтр по роли (manager, mentor, director, admin)'),
            OpenApiParameter('has_mentor_profile', bool, description='Наличие профиля ментора'),
            OpenApiParameter('is_active', bool, description='Активен ли пользователь'),
            OpenApiParameter('search', str, description='Поиск по username, email, имени'),
            OpenApiParameter('ordering', str, description='Сортировка (например: -date_joined, username)'),
        ],
        responses={200: UserListSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        tags=['users'],
        summary='Детальная информация о пользователе',
        description='Получение полной информации о пользователе по ID',
        responses={200: UserDetailSerializer},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        tags=['users'],
        summary='Создание пользователя',
        description='Создание нового пользователя с указанием роли и пароля',
        request=UserCreateUpdateSerializer,
        responses={201: UserDetailSerializer},
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        tags=['users'],
        summary='Обновление пользователя',
        description='Полное обновление данных пользователя',
        request=UserCreateUpdateSerializer,
        responses={200: UserDetailSerializer},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        tags=['users'],
        summary='Частичное обновление пользователя',
        description='Частичное обновление данных пользователя (PATCH)',
        request=UserCreateUpdateSerializer(partial=True),
        responses={200: UserDetailSerializer},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @extend_schema(
        tags=['users'],
        summary='Удаление пользователя',
        description='Безвозвратное удаление пользователя с каскадным удалением ActionLog',
        responses={204: None},
    )
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Каскадное удаление связанных ActionLog
        from audit.models import ActionLog
        ActionLog.objects.filter(user=instance).delete()
        
        # Удаляем пользователя
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
