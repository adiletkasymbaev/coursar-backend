import re
import secrets
import string
from rest_framework import serializers
from people.models import Student, Mentor
from accounts.models import User


# ==================== STUDENT SERIALIZERS ====================

class StudentListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка студентов"""
    full_name = serializers.SerializerMethodField()
    source_display = serializers.CharField(source='get_source_display', read_only=True)
    age = serializers.IntegerField(read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Student
        fields = [
            'id', 'full_name', 'last_name', 'first_name', 'middle_name',
            'phone', 'parent_phone', 'birth_date', 'age',
            'source', 'source_display', 'comment',
            'created_at', 'created_by_name'
        ]
        read_only_fields = ['id', 'age', 'created_at']

    def get_full_name(self, obj) -> str:
        return f"{obj.last_name} {obj.first_name}"


class StudentCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания студента"""
    middle_name = serializers.CharField(required=False, allow_blank=True)
    parent_phone = serializers.CharField(required=False, allow_blank=True)
    birth_date = serializers.DateField(required=False, allow_null=True)

    class Meta:
        model = Student
        fields = [
            'id', 'last_name', 'first_name', 'middle_name',
            'phone', 'parent_phone', 'birth_date',
            'source', 'comment'
        ]

    def validate(self, attrs):
        # Проверка на дублирование по телефону
        phone = attrs.get('phone')
        if Student.objects.filter(phone=phone).exists():
            raise serializers.ValidationError({
                'phone': 'Студент с таким номером телефона уже существует'
            })
        return attrs


class StudentDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о студенте"""
    full_name = serializers.SerializerMethodField()
    source_display = serializers.CharField(source='get_source_display', read_only=True)
    age = serializers.IntegerField(read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    enrollments_count = serializers.SerializerMethodField()
    
    # Финансовые поля
    total_invoiced = serializers.IntegerField(read_only=True, help_text="Общая сумма счетов")
    total_paid = serializers.IntegerField(read_only=True, help_text="Общая сумма оплат")
    balance = serializers.IntegerField(read_only=True, help_text="Баланс (положительный = должен)")
    is_overdue = serializers.BooleanField(read_only=True, help_text="Есть ли просрочка")
    overdue_days = serializers.IntegerField(read_only=True, help_text="Дней просрочки")
    overdue_amount = serializers.IntegerField(read_only=True, help_text="Сумма просрочки")

    class Meta:
        model = Student
        fields = [
            'id', 'full_name', 'last_name', 'first_name', 'middle_name',
            'phone', 'parent_phone', 'birth_date', 'age',
            'source', 'source_display', 'comment',
            'created_at', 'created_by_name', 'enrollments_count',
            # Финансы
            'total_invoiced', 'total_paid', 'balance',
            'is_overdue', 'overdue_days', 'overdue_amount'
        ]
        read_only_fields = fields

    def get_full_name(self, obj) -> str:
        return f"{obj.last_name} {obj.first_name}"

    def get_enrollments_count(self, obj) -> int:
        return obj.enrollments.count()


class StudentUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления студента"""
    full_name = serializers.SerializerMethodField()
    age = serializers.IntegerField(read_only=True)
    middle_name = serializers.CharField(required=False, allow_blank=True)
    parent_phone = serializers.CharField(required=False, allow_blank=True)
    birth_date = serializers.DateField(required=False, allow_null=True)

    class Meta:
        model = Student
        fields = [
            'id', 'full_name', 'last_name', 'first_name', 'middle_name',
            'phone', 'parent_phone', 'birth_date', 'age',
            'source', 'comment'
        ]
        read_only_fields = ['id', 'age']

    def get_full_name(self, obj) -> str:
        return f"{obj.last_name} {obj.first_name}"

    def validate(self, attrs):
        phone = attrs.get('phone')
        if phone:
            # Проверка на дублирование (исключая текущего студента)
            if Student.objects.filter(phone=phone).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError({
                    'phone': 'Студент с таким номером телефона уже существует'
                })
        return attrs


# ==================== STUDENT FINANCIAL SERIALIZERS ====================

class StudentFinancialStatsSerializer(serializers.Serializer):
    """Финансовая статистика студента"""
    total_invoiced = serializers.IntegerField(help_text="Общая сумма всех счетов")
    total_paid = serializers.IntegerField(help_text="Общая сумма оплат")
    balance = serializers.IntegerField(help_text="Баланс (положительный = должен студент)")
    is_overdue = serializers.BooleanField(help_text="Есть ли просрочка")
    overdue_since = serializers.DateField(allow_null=True, help_text="Дата начала просрочки")
    overdue_days = serializers.IntegerField(help_text="Сколько дней длится просрочка")
    overdue_amount = serializers.IntegerField(help_text="Сумма задолженности по просроченным счетам")
    total_pending = serializers.IntegerField(help_text="Общая сумма к оплате")
    overdue_invoices_count = serializers.IntegerField(help_text="Количество просроченных счетов")
    active_enrollments_count = serializers.IntegerField(help_text="Количество активных зачислений")


# ==================== MENTOR SERIALIZERS ====================

class MentorListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка менторов"""
    groups_count = serializers.SerializerMethodField()

    class Meta:
        model = Mentor
        fields = [
            'id', 'full_name', 'phone', 'specializations',
            'is_active', 'groups_count'
        ]
        read_only_fields = fields

    def get_groups_count(self, obj) -> int:
        return obj.group_set.count()


class MentorCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания ментора"""
    class Meta:
        model = Mentor
        fields = [
            'id', 'full_name', 'phone', 'specializations', 'is_active'
        ]

    def validate_specializations(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Специализации должны быть списком")
        return value

    def validate_phone(self, value):
        # Убираем все не-цифровые символы для проверки
        digits = re.sub(r'\D', '', value)
        if len(digits) < 7:
            raise serializers.ValidationError("Телефон должен содержать минимум 7 цифр")
        return value

    def create(self, validated_data):
        # Создаём ментора
        mentor = super().create(validated_data)

        # Генерируем учётные данные для ментора
        self._create_mentor_user(mentor)

        return mentor

    def _create_mentor_user(self, mentor):
        """Создаёт User для ментора с логином из ФИ и случайным паролем"""
        # Генерируем логин из ФИ
        full_name = mentor.full_name.strip()
        parts = full_name.split()

        if len(parts) >= 2:
            # Фамилия + первая буква имени: ivanov_i
            translit_map = {
                'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd',
                'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i',
                'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n',
                'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
                'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch',
                'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '',
                'э': 'e', 'ю': 'yu', 'я': 'ya',
            }

            def transliterate(text):
                return ''.join(translit_map.get(ch.lower(), ch) for ch in text)

            last_name_part = transliterate(parts[0])
            first_initial = transliterate(parts[1][0]) if len(parts[1]) > 0 else ''
            base_username = f"{last_name_part}_{first_initial}".lower()
        else:
            # Если ФИ одно слово — транслитируем
            base_username = ''.join(
                'a' if ch.lower() in 'а' else ch.lower()
                for ch in full_name
            )[:20]

        # Очищаем username от недопустимых символов
        username = re.sub(r'[^a-zA-Z0-9_.@+-]', '', base_username)
        if not username:
            username = f"mentor_{mentor.id.hex[:8]}"

        # Убеждаемся в уникальности
        original_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{original_username}_{counter}"
            counter += 1

        # Генерируем случайный пароль
        password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))

        # Создаём пользователя
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=parts[1] if len(parts) > 1 else '',
            last_name=parts[0] if len(parts) > 0 else '',
            role=User.Role.MENTOR,
            mentor_profile=mentor
        )

        # Сохраняем сгенерированный пароль в поле phone comment
        # (менеджер должен передать ментору логин/пароль)
        # Возвращаем их в ответе через context
        if not hasattr(self, '_generated_credentials'):
            self._generated_credentials = {}
        self._generated_credentials = {
            'username': username,
            'password': password
        }

        return mentor

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if hasattr(self, '_generated_credentials') and self._generated_credentials:
            data['generated_credentials'] = self._generated_credentials
        return data


class MentorDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о менторе"""
    groups_count = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()
    has_user_account = serializers.SerializerMethodField()

    class Meta:
        model = Mentor
        fields = [
            'id', 'full_name', 'phone', 'specializations',
            'is_active', 'groups_count', 'groups', 'has_user_account'
        ]
        read_only_fields = fields

    def get_groups_count(self, obj) -> int:
        return obj.group_set.count()

    def get_groups(self, obj) -> list:
        groups = obj.group_set.all()[:5]  # Только первые 5 групп
        return [{'id': str(g.id), 'name': g.name} for g in groups]

    def get_has_user_account(self, obj) -> bool:
        return hasattr(obj, 'django_user') and obj.django_user is not None


class MentorUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления ментора"""

    class Meta:
        model = Mentor
        fields = [
            'id', 'full_name', 'phone', 'specializations', 'is_active'
        ]
        read_only_fields = ['id']

    def validate_specializations(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Специализации должны быть списком")
        return value
