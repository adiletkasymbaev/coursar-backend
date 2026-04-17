from rest_framework import serializers
from django.utils.timezone import now
from groups.models import Group, Enrollment, Schedule
from catalog.models import Course, Room
from people.models import Student, Mentor
from accounts.models import User


# ==================== GROUP SERIALIZERS ====================

class CourseShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор курса"""
    class Meta:
        model = Course
        fields = ['id', 'name', 'category']
        read_only_fields = fields


class RoomShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор аудитории"""
    class Meta:
        model = Room
        fields = ['id', 'name', 'capacity']
        read_only_fields = fields


class MentorShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор ментора"""
    class Meta:
        model = Mentor
        fields = ['id', 'full_name', 'specializations']
        read_only_fields = fields


class GroupListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка групп"""
    course = CourseShortSerializer(read_only=True)
    mentor = MentorShortSerializer(read_only=True)
    room = RoomShortSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    active_students_count = serializers.SerializerMethodField()
    course_id = serializers.UUIDField(write_only=True)
    mentor_id = serializers.UUIDField(write_only=True)
    room_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'course', 'mentor', 'room',
            'course_id', 'mentor_id', 'room_id',
            'default_price', 'max_students', 'schedule',
            'started_at', 'prep_lesson_at', 'ended_at',
            'status', 'status_display', 'active_students_count', 'created_at'
        ]
        read_only_fields = ['id', 'active_students_count', 'created_at']

    def get_active_students_count(self, obj) -> int:
        return obj.active_students_count


class GroupCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания группы"""
    course_id = serializers.UUIDField(write_only=True)
    mentor_id = serializers.UUIDField(write_only=True)
    room_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'course_id', 'mentor_id', 'room_id',
            'group_type', 'default_price', 'max_students', 'schedule',
            'started_at', 'prep_lesson_at', 'status'
        ]

    def validate_default_price(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Цена не может быть отрицательной")
        return value

    def validate(self, attrs):
        course_id = attrs.get('course_id')
        mentor_id = attrs.get('mentor_id')
        room_id = attrs.get('room_id')
        started_at = attrs.get('started_at')
        max_students = attrs.get('max_students')
        group_type = attrs.get('group_type', Group.GroupType.REGULAR)

        # Проверка курса
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            raise serializers.ValidationError({'course_id': 'Курс не найден'})

        # Проверка ментора
        try:
            mentor = Mentor.objects.get(id=mentor_id)
        except Mentor.DoesNotExist:
            raise serializers.ValidationError({'mentor_id': 'Ментор не найден'})

        # Проверка аудитории
        try:
            room = Room.objects.get(id=room_id)
        except Room.DoesNotExist:
            raise serializers.ValidationError({'room_id': 'Аудитория не найдена'})

        # Проверка вместимости
        if max_students <= 0:
            raise serializers.ValidationError({
                'max_students': 'Максимальное количество студентов должно быть больше 0'
            })

        # Для индивидуальных групп max_students должен быть 1
        if group_type == Group.GroupType.INDIVIDUAL and max_students > 1:
            raise serializers.ValidationError({
                'max_students': 'Для индивидуальной группы максимальное количество студентов должно быть 1'
            })

        attrs['course'] = course
        attrs['mentor'] = mentor
        attrs['room'] = room
        attrs['group_type'] = group_type
        attrs.pop('course_id', None)
        attrs.pop('mentor_id', None)
        attrs.pop('room_id', None)

        return attrs


class GroupDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о группе"""
    course = CourseShortSerializer(read_only=True)
    mentor = MentorShortSerializer(read_only=True)
    room = RoomShortSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    group_type_display = serializers.CharField(source='get_group_type_display', read_only=True)
    active_students_count = serializers.SerializerMethodField()
    enrollments_count = serializers.SerializerMethodField()
    schedules_count = serializers.SerializerMethodField()

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'course', 'mentor', 'room',
            'group_type', 'group_type_display',
            'default_price', 'max_students', 'schedule',
            'started_at', 'prep_lesson_at', 'ended_at',
            'status', 'status_display', 'active_students_count',
            'enrollments_count', 'schedules_count', 'created_at'
        ]
        read_only_fields = fields

    def get_active_students_count(self, obj) -> int:
        return obj.active_students_count

    def get_enrollments_count(self, obj) -> int:
        return obj.enrollments.count()

    def get_schedules_count(self, obj) -> int:
        return obj.schedules.count()


class GroupUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления группы"""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    active_students_count = serializers.SerializerMethodField()

    class Meta:
        model = Group
        fields = [
            'id', 'name', 'default_price', 'max_students', 'schedule',
            'started_at', 'prep_lesson_at', 'ended_at',
            'status', 'status_display', 'active_students_count'
        ]
        read_only_fields = ['id', 'active_students_count', 'created_at']

    def validate_default_price(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Цена не может быть отрицательной")
        return value

    def get_active_students_count(self, obj) -> int:
        return obj.active_students_count


# ==================== SCHEDULE SERIALIZERS ====================

class ScheduleListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка расписаний"""
    day_of_week_display = serializers.CharField(source='get_day_of_week_display', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    group_id = serializers.UUIDField(source='group.id', read_only=True)
    duration_minutes = serializers.IntegerField(read_only=True)
    is_valid = serializers.BooleanField(read_only=True)
    room_name = serializers.CharField(source='room.name', read_only=True, allow_null=True)

    class Meta:
        model = Schedule
        fields = [
            'id', 'group', 'group_id', 'group_name',
            'day_of_week', 'day_of_week_display',
            'start_time', 'end_time', 'duration_minutes',
            'valid_until', 'is_valid', 'room', 'room_name',
            'note', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields


class ScheduleCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания элемента расписания"""
    group_id = serializers.UUIDField(write_only=True)
    room_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    # Поддержка нескольких дней недели
    days_of_week = serializers.ListField(
        child=serializers.ChoiceField(choices=Schedule.DayOfWeek.choices),
        write_only=True,
        required=False,
        allow_empty=False,
        help_text="Список дней недели. Если не указан, используется day_of_week"
    )
    # day_of_week делаем необязательным
    day_of_week = serializers.ChoiceField(
        choices=Schedule.DayOfWeek.choices,
        required=False,
        allow_blank=True
    )

    class Meta:
        model = Schedule
        fields = [
            'id', 'group_id',
            'day_of_week', 'start_time', 'end_time',
            'valid_until', 'room_id', 'note', 'is_active',
            'days_of_week'
        ]

    def validate(self, attrs):
        group_id = attrs.get('group_id')
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')
        room_id = attrs.get('room_id')
        days_of_week = attrs.get('days_of_week')
        day_of_week = attrs.get('day_of_week')

        # Проверка группы
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            raise serializers.ValidationError({'group_id': 'Группа не найдена'})

        # Проверка времени
        if start_time >= end_time:
            raise serializers.ValidationError({
                'end_time': 'Время окончания должно быть позже времени начала'
            })

        # Проверка комнаты
        room = None
        if room_id:
            try:
                room = Room.objects.get(id=room_id)
            except Room.DoesNotExist:
                raise serializers.ValidationError({'room_id': 'Комната не найдена'})

        # Проверка дней недели
        if not days_of_week and not day_of_week:
            raise serializers.ValidationError({
                'day_of_week': 'Необходимо указать day_of_week или days_of_week'
            })

        attrs['group'] = group
        attrs.pop('group_id', None)
        if room:
            attrs['room'] = room
            attrs.pop('room_id', None)

        return attrs

    def create(self, validated_data):
        days_of_week = validated_data.pop('days_of_week', None)
        day_of_week = validated_data.pop('day_of_week', None)
        
        # Если указаны несколько дней, создаём несколько записей
        if days_of_week:
            created_schedules = []
            for day in days_of_week:
                schedule = Schedule.objects.create(
                    day_of_week=day,
                    **validated_data
                )
                created_schedules.append(schedule)
            # Возвращаем первый созданный (для совместимости)
            return created_schedules[0]
        elif day_of_week:
            # Создаём одну запись
            validated_data['day_of_week'] = day_of_week
            return Schedule.objects.create(**validated_data)
        else:
            raise serializers.ValidationError({
                'day_of_week': 'Необходимо указать day_of_week или days_of_week'
            })


class ScheduleDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о расписании"""
    group = serializers.SerializerMethodField()
    day_of_week_display = serializers.CharField(source='get_day_of_week_display', read_only=True)
    duration_minutes = serializers.IntegerField(read_only=True)
    is_valid = serializers.BooleanField(read_only=True)
    room = serializers.SerializerMethodField()

    class Meta:
        model = Schedule
        fields = [
            'id', 'group', 'day_of_week', 'day_of_week_display',
            'start_time', 'end_time', 'duration_minutes',
            'valid_until', 'is_valid', 'room',
            'note', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields

    def get_group(self, obj) -> dict:
        return {
            'id': str(obj.group.id),
            'name': obj.group.name,
            'course_name': obj.group.course.name
        }

    def get_room(self, obj) -> dict:
        if not obj.room:
            return None
        return {
            'id': str(obj.room.id),
            'name': obj.room.name
        }


class ScheduleUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления расписания"""
    day_of_week_display = serializers.CharField(source='get_day_of_week_display', read_only=True)
    duration_minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Schedule
        fields = [
            'day_of_week', 'start_time', 'end_time',
            'valid_until', 'note', 'is_active',
            'day_of_week_display', 'duration_minutes'
        ]

    def validate(self, attrs):
        start_time = attrs.get('start_time', self.instance.start_time if self.instance else None)
        end_time = attrs.get('end_time', self.instance.end_time if self.instance else None)

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({
                'end_time': 'Время окончания должно быть позже времени начала'
            })

        return attrs


# ==================== ENROLLMENT SERIALIZERS ====================

class StudentShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор студента"""
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ['id', 'full_name', 'phone']
        read_only_fields = fields

    def get_full_name(self, obj) -> str:
        return f"{obj.last_name} {obj.first_name}"


class GroupShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор группы"""
    course_name = serializers.CharField(source='course.name', read_only=True)
    mentor_name = serializers.CharField(source='mentor.full_name', read_only=True)

    class Meta:
        model = Group
        fields = ['id', 'name', 'course_name', 'mentor_name']
        read_only_fields = fields


class EnrollmentListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка зачислений"""
    student = StudentShortSerializer(read_only=True)
    group = GroupShortSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    exit_reason_display = serializers.CharField(source='get_exit_reason_display', read_only=True, allow_null=True)
    contract_status_display = serializers.CharField(source='get_contract_status_display', read_only=True)
    effective_price = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    student_id = serializers.UUIDField(write_only=True)
    group_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'group', 'student_id', 'group_id',
            'status', 'status_display', 'custom_price', 'locked_price',
            'effective_price', 'enrolled_at', 'exited_at',
            'exit_reason', 'exit_reason_display', 'exit_comment',
            'freeze_until', 'contract_status', 'contract_status_display',
            'contract_signed_at'
        ]
        read_only_fields = ['id', 'effective_price', 'locked_price', 'enrolled_at']


class EnrollmentCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания зачисления"""
    student_id = serializers.UUIDField(write_only=True)
    group_id = serializers.UUIDField(write_only=True)
    enrolled_at = serializers.DateField(required=False)
    # Цена будет взята из курса автоматически
    custom_price = serializers.IntegerField(required=False, allow_null=True, min_value=0)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student_id', 'group_id',
            'custom_price',
            'enrolled_at', 'contract_status'
        ]

    def validate(self, attrs):
        student_id = attrs.get('student_id')
        group_id = attrs.get('group_id')

        # Проверка студента
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            raise serializers.ValidationError({'student_id': 'Студент не найден'})

        # Проверка группы
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            raise serializers.ValidationError({'group_id': 'Группа не найдена'})

        # Проверка: студент уже не зачислен в эту группу
        if Enrollment.objects.filter(
            student=student,
            group=group,
            status=Enrollment.Status.ACTIVE
        ).exists():
            raise serializers.ValidationError({
                'group_id': 'Студент уже зачислен в эту группу'
            })

        attrs['student'] = student
        attrs['group'] = group
        attrs.pop('student_id', None)
        attrs.pop('group_id', None)

        return attrs

    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        if 'enrolled_at' not in validated_data:
            validated_data['enrolled_at'] = now().date()

        # Фиксируем авто-цену на момент зачисления
        group = validated_data['group']
        custom_price = validated_data.get('custom_price')
        validated_data['locked_price'] = (
            custom_price
            or group.default_price
            or group.course.default_price
        )

        # Если custom_price не указан, не заполняем его автоматически —
        # пусть effective_price использует locked_price
        # custom_price = ручная цена менеджера, locked_price = авто-цена

        return super().create(validated_data)


class EnrollmentDetailSerializer(serializers.ModelSerializer):
    """Сериализатор для детальной информации о зачислении"""
    student = StudentShortSerializer(read_only=True)
    group = GroupShortSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    exit_reason_display = serializers.CharField(source='get_exit_reason_display', read_only=True, allow_null=True)
    contract_status_display = serializers.CharField(source='get_contract_status_display', read_only=True)
    effective_price = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    # Финансовые поля
    total_invoiced = serializers.IntegerField(read_only=True, help_text="Общая сумма счетов")
    total_paid = serializers.IntegerField(read_only=True, help_text="Общая сумма оплат")
    balance = serializers.IntegerField(read_only=True, help_text="Баланс (положительный = должен)")
    is_overdue = serializers.BooleanField(read_only=True, help_text="Есть ли просрочка")
    overdue_days = serializers.IntegerField(read_only=True, help_text="Дней просрочки")
    overdue_amount = serializers.IntegerField(read_only=True, help_text="Сумма просрочки")
    total_pending = serializers.IntegerField(read_only=True, help_text="Сумма к оплате")

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'group',
            'status', 'status_display', 'custom_price', 'locked_price',
            'effective_price', 'enrolled_at', 'exited_at',
            'exit_reason', 'exit_reason_display', 'exit_comment',
            'freeze_until', 'contract_status', 'contract_status_display',
            'contract_signed_at', 'created_by_name',
            # Финансы
            'total_invoiced', 'total_paid', 'balance',
            'is_overdue', 'overdue_days', 'overdue_amount', 'total_pending'
        ]
        read_only_fields = fields


class EnrollmentUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления зачисления"""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    effective_price = serializers.DecimalField(read_only=True, max_digits=10, decimal_places=2)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'status', 'status_display',
            'custom_price', 'locked_price', 'effective_price',
            'exited_at', 'exit_reason', 'exit_comment',
            'freeze_until', 'contract_status', 'contract_signed_at'
        ]
        read_only_fields = ['id', 'effective_price', 'locked_price', 'enrolled_at']


class EnrollmentExitSerializer(serializers.Serializer):
    """Сериализатор для отчисления студента"""
    exit_reason = serializers.ChoiceField(choices=Enrollment.ExitReason.choices)
    exit_comment = serializers.CharField(required=False, allow_blank=True)
    exited_at = serializers.DateField(required=False)


# ==================== FINANCIAL SERIALIZERS ====================

class EnrollmentFinancialStatsSerializer(serializers.Serializer):
    """Финансовая статистика по зачислению"""
    total_invoiced = serializers.IntegerField(help_text="Общая сумма всех счетов")
    total_paid = serializers.IntegerField(help_text="Общая сумма оплат")
    balance = serializers.IntegerField(help_text="Баланс (положительный = должен студент)")
    is_overdue = serializers.BooleanField(help_text="Есть ли просрочка")
    overdue_since = serializers.DateField(allow_null=True, help_text="Дата начала просрочки")
    overdue_days = serializers.IntegerField(help_text="Сколько дней длится просрочка")
    overdue_amount = serializers.IntegerField(help_text="Сумма задолженности по просроченным счетам")
    total_pending = serializers.IntegerField(help_text="Общая сумма к оплате (все активные счета)")
    overdue_invoices_count = serializers.IntegerField(help_text="Количество просроченных счетов")


# ==================== STATISTICS SERIALIZERS ====================

class StudentsStatSerializer(serializers.Serializer):
    """Статистика по студентам"""
    total = serializers.IntegerField()
    active = serializers.IntegerField()


class GroupsByStatusStatSerializer(serializers.Serializer):
    """Статистика групп по статусам"""
    recruiting = serializers.IntegerField()
    active = serializers.IntegerField()
    finished = serializers.IntegerField()
    cancelled = serializers.IntegerField()


class MentorsStatSerializer(serializers.Serializer):
    """Статистика по менторам"""
    total = serializers.IntegerField()
    active = serializers.IntegerField()


class GeneralStatisticsSerializer(serializers.Serializer):
    """Общая статистика"""
    students = StudentsStatSerializer()
    groups = serializers.DictField(child=serializers.IntegerField())
    mentors = MentorsStatSerializer()


class StudentInGroupSerializer(serializers.Serializer):
    """Студент в группе"""
    group__id = serializers.UUIDField()
    group__name = serializers.CharField()
    student_count = serializers.IntegerField()


class StudentMultipleGroupsSerializer(serializers.Serializer):
    """Студент в нескольких группах"""
    student__id = serializers.UUIDField()
    student__last_name = serializers.CharField()
    student__first_name = serializers.CharField()
    groups_count = serializers.IntegerField()


class StudentsStatisticsSerializer(serializers.Serializer):
    """Статистика по студентам"""
    total = serializers.IntegerField()
    by_status = serializers.DictField(child=serializers.IntegerField())
    in_groups = StudentInGroupSerializer(many=True)
    in_multiple_groups = StudentMultipleGroupsSerializer(many=True)


class GroupByStatusItemSerializer(serializers.Serializer):
    """Элемент статистики групп по статусам"""
    status = serializers.CharField()
    count = serializers.IntegerField()


class GroupByCourseItemSerializer(serializers.Serializer):
    """Элемент статистики групп по курсам"""
    course__id = serializers.UUIDField()
    course__name = serializers.CharField()
    count = serializers.IntegerField()


class GroupByMentorItemSerializer(serializers.Serializer):
    """Элемент статистики групп по менторам"""
    mentor__id = serializers.UUIDField()
    mentor__full_name = serializers.CharField()
    count = serializers.IntegerField()


class ActiveGroupItemSerializer(serializers.Serializer):
    """Активная группа со студентами"""
    id = serializers.UUIDField()
    name = serializers.CharField()
    course__name = serializers.CharField()
    mentor__full_name = serializers.CharField()
    student_count = serializers.IntegerField()
    max_students = serializers.IntegerField()


class GroupsStatisticsSerializer(serializers.Serializer):
    """Статистика по группам"""
    total = serializers.IntegerField()
    by_status = GroupByStatusItemSerializer(many=True)
    by_course = GroupByCourseItemSerializer(many=True)
    by_mentor = GroupByMentorItemSerializer(many=True)
    active_groups = ActiveGroupItemSerializer(many=True)


class MentorStatItemSerializer(serializers.Serializer):
    """Статистика ментора"""
    id = serializers.UUIDField()
    full_name = serializers.CharField()
    is_active = serializers.BooleanField()
    groups_count = serializers.IntegerField()
    active_groups_count = serializers.IntegerField()
    active_students_count = serializers.IntegerField()


class MentorWithoutGroupsSerializer(serializers.Serializer):
    """Ментор без групп"""
    id = serializers.UUIDField()
    full_name = serializers.CharField()
    is_active = serializers.BooleanField()


class MentorsStatisticsSerializer(serializers.Serializer):
    """Статистика по менторам"""
    total = serializers.IntegerField()
    active = serializers.IntegerField()
    mentors = MentorStatItemSerializer(many=True)
    without_groups = MentorWithoutGroupsSerializer(many=True)


# ==================== INVOICE CREATION SERIALIZERS ====================

class GroupInvoiceCreateSerializer(serializers.Serializer):
    """Сериализатор для массового создания счетов группе"""
    period_start = serializers.DateField(
        required=True,
        help_text="Начало периода оплаты (например, 2024-03-01)"
    )
    period_end = serializers.DateField(
        required=True,
        help_text="Конец периода оплаты (например, 2024-03-31)"
    )
    due_date = serializers.DateField(
        required=True,
        help_text="Дедлайн оплаты (например, 2024-03-10)"
    )
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        help_text="Комментарий к счёту (опционально)"
    )

    def validate(self, attrs):
        period_start = attrs.get('period_start')
        period_end = attrs.get('period_end')
        due_date = attrs.get('due_date')

        # Проверка дат
        if period_start >= period_end:
            raise serializers.ValidationError({
                'period_start': 'Дата начала должна быть раньше даты окончания'
            })
        if due_date < period_start:
            raise serializers.ValidationError({
                'due_date': 'Дата дедлайна должна быть после даты начала периода'
            })

        return attrs
