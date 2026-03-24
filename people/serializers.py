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


class MentorDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о менторе"""
    groups_count = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()

    class Meta:
        model = Mentor
        fields = [
            'id', 'full_name', 'phone', 'specializations',
            'is_active', 'groups_count', 'groups'
        ]
        read_only_fields = fields

    def get_groups_count(self, obj) -> int:
        return obj.group_set.count()

    def get_groups(self, obj) -> list:
        groups = obj.group_set.all()[:5]  # Только первые 5 групп
        return [{'id': str(g.id), 'name': g.name} for g in groups]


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
