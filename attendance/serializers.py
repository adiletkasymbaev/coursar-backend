from rest_framework import serializers
from django.utils.timezone import now
from attendance.models import Attendance, MentorAttendance, MentorQRToken
from groups.models import Group, Enrollment
from people.models import Student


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
        fields = ['id', 'name', 'course_name', 'mentor_name', 'status']
        read_only_fields = fields


class EnrollmentShortSerializer(serializers.ModelSerializer):
    """Краткий сериализатор зачисления"""
    student = StudentShortSerializer(read_only=True)
    group = GroupShortSerializer(read_only=True)
    student_id = serializers.UUIDField(write_only=True, required=False)
    group_id = serializers.UUIDField(write_only=True, required=False)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'group', 'student_id', 'group_id',
            'status', 'custom_price', 'enrolled_at'
        ]
        read_only_fields = ['id', 'student', 'group', 'enrolled_at']


class AttendanceListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка посещаемости"""
    student = StudentShortSerializer(read_only=True)
    group = GroupShortSerializer(read_only=True)
    enrollment_id = serializers.UUIDField(source='enrollment.id', read_only=True, allow_null=True)
    marked_by_name = serializers.CharField(source='marked_by.get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Attendance
        fields = [
            'id', 'enrollment_id', 'student', 'group', 'lesson_date',
            'status', 'status_display', 'note', 'marked_by_name', 'marked_at'
        ]
        read_only_fields = fields


class AttendanceCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания записи посещаемости"""
    student_id = serializers.UUIDField(write_only=True)
    group_id = serializers.UUIDField(write_only=True)
    enrollment_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Attendance
        fields = [
            'id', 'enrollment_id', 'student_id', 'group_id',
            'lesson_date', 'status', 'note'
        ]

    def validate(self, attrs):
        from django.core.exceptions import ValidationError
        
        student_id = attrs.get('student_id')
        group_id = attrs.get('group_id')
        enrollment_id = attrs.get('enrollment_id')
        status = attrs.get('status')
        lesson_date = attrs.get('lesson_date')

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

        # Проверка enrollment
        enrollment = None
        if enrollment_id:
            try:
                enrollment = Enrollment.objects.get(
                    id=enrollment_id,
                    student=student,
                    group=group
                )
            except Enrollment.DoesNotExist:
                raise serializers.ValidationError({
                    'enrollment_id': 'Зачисление не найдено для данного студента и группы'
                })
        else:
            # Если enrollment не указан, статус должен быть TRIAL
            if status != Attendance.Status.TRIAL:
                raise serializers.ValidationError({
                    'status': 'Для пробного занятия статус должен быть "trial"'
                })

        # Проверка на дублирование
        if enrollment:
            if Attendance.objects.filter(
                enrollment=enrollment,
                lesson_date=lesson_date
            ).exists():
                raise serializers.ValidationError({
                    'lesson_date': 'Посещаемость уже отмечена для этого студента на эту дату'
                })
        else:
            if Attendance.objects.filter(
                student=student,
                group=group,
                lesson_date=lesson_date,
                status=Attendance.Status.TRIAL
            ).exists():
                raise serializers.ValidationError({
                    'lesson_date': 'Пробное посещение уже отмечено для этого студента в этой группе на эту дату'
                })

        attrs['student'] = student
        attrs['group'] = group
        attrs['enrollment'] = enrollment
        attrs.pop('student_id', None)
        attrs.pop('group_id', None)
        attrs.pop('enrollment_id', None)
        
        return attrs

    def create(self, validated_data):
        validated_data['marked_by'] = self.context['request'].user
        return super().create(validated_data)


class AttendanceUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления записи посещаемости"""
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    marked_by_name = serializers.CharField(source='marked_by.get_full_name', read_only=True)

    class Meta:
        model = Attendance
        fields = [
            'id', 'lesson_date', 'status', 'note',
            'status_display', 'marked_by_name', 'marked_at'
        ]
        read_only_fields = ['id', 'lesson_date', 'marked_by_name', 'marked_at']

    def update(self, instance, validated_data):
        # marked_by обновляется только если пользователь имеет право
        if 'marked_by' not in validated_data:
            validated_data['marked_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class AttendanceBulkCreateSerializer(serializers.Serializer):
    """Сериализатор для массового создания записей посещаемости"""
    group_id = serializers.UUIDField()
    lesson_date = serializers.DateField()
    attendances = serializers.ListField(
        child=serializers.DictField(),
        write_only=True
    )

    def validate(self, attrs):
        group_id = attrs.get('group_id')
        lesson_date = attrs.get('lesson_date')
        attendances = attrs.get('attendances')

        # Проверка группы
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            raise serializers.ValidationError({'group_id': 'Группа не найдена'})

        # Валидация каждой записи
        student_ids = [a.get('student_id') for a in attendances]
        enrollments = Enrollment.objects.filter(
            group=group,
            student_id__in=student_ids,
            status=Enrollment.Status.ACTIVE
        ).select_related('student')
        
        enrollment_map = {str(e.student.id): e for e in enrollments}

        validated_attendances = []
        errors = {}

        for i, attendance in enumerate(attendances):
            student_id = attendance.get('student_id')
            status = attendance.get('status', Attendance.Status.PRESENT)
            note = attendance.get('note', '')

            if not student_id:
                errors[f'attendances_{i}_student_id'] = ['student_id обязателен']
                continue

            if student_id not in enrollment_map:
                errors[f'attendances_{i}'] = ['Студент не зачислен в эту группу']
                continue

            enrollment = enrollment_map[student_id]

            # Проверка на дублирование
            if Attendance.objects.filter(
                enrollment=enrollment,
                lesson_date=lesson_date
            ).exists():
                errors[f'attendances_{i}'] = ['Посещаемость уже отмечена']
                continue

            validated_attendances.append({
                'enrollment': enrollment,
                'student': enrollment.student,
                'group': group,
                'lesson_date': lesson_date,
                'status': status,
                'note': note
            })

        if errors:
            raise serializers.ValidationError(errors)

        attrs['validated_attendances'] = validated_attendances
        attrs['group'] = group
        return attrs

    def create(self, validated_data):
        attendances_to_create = validated_data['validated_attendances']
        group = validated_data['group']
        marked_by = self.context['request'].user

        attendances = []
        for data in attendances_to_create:
            attendances.append(
                Attendance(
                    enrollment=data['enrollment'],
                    student=data['student'],
                    group=data['group'],
                    lesson_date=data['lesson_date'],
                    status=data['status'],
                    note=data['note'],
                    marked_by=marked_by
                )
            )

        return Attendance.objects.bulk_create(attendances)


# ==================== MENTOR ATTENDANCE SERIALIZERS ====================

class MentorShortForAttendanceSerializer(serializers.ModelSerializer):
    """Краткий сериализатор ментора"""
    class Meta:
        model = __import__('people.models', fromlist=['Mentor']).Mentor
        fields = ['id', 'full_name']
        read_only_fields = fields


class MentorAttendanceListSerializer(serializers.ModelSerializer):
    """Сериализатор для списка посещений менторов"""
    mentor = MentorShortForAttendanceSerializer(read_only=True)
    mentor_id = serializers.UUIDField(write_only=True, required=False)
    cancelled_by_name = serializers.CharField(source='cancelled_by.get_full_name', read_only=True, allow_null=True)
    device_model_display = serializers.CharField(source='get_device_model', read_only=True)

    class Meta:
        model = MentorAttendance
        fields = [
            'id', 'mentor', 'mentor_id', 'visit_date',
            'check_in', 'check_out', 'work_duration_minutes',
            'device_fingerprint', 'device_model', 'device_model_display',
            'is_from_different_device',
            'is_archived', 'is_cancelled', 'cancelled_by_name', 'cancelled_at', 'cancellation_note',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'work_duration_minutes', 'created_at', 'updated_at', 'is_cancelled']


class MentorAttendanceDetailSerializer(serializers.ModelSerializer):
    """Детальный сериализатор посещения ментора"""
    mentor = MentorShortForAttendanceSerializer(read_only=True)
    cancelled_by_name = serializers.CharField(source='cancelled_by.get_full_name', read_only=True, allow_null=True)
    device_model_display = serializers.CharField(source='get_device_model', read_only=True)

    class Meta:
        model = MentorAttendance
        fields = [
            'id', 'mentor', 'visit_date',
            'check_in', 'check_out', 'work_duration_minutes',
            'device_fingerprint', 'device_model', 'device_model_display',
            'is_from_different_device',
            'is_archived', 'is_cancelled', 'cancelled_by_name', 'cancelled_at', 'cancellation_note',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields


# ==================== USER SERIALIZERS ====================

class UserMentorProfileSerializer(serializers.ModelSerializer):
    """Краткий сериализатор профиля ментора для пользователя"""
    class Meta:
        model = __import__('people.models', fromlist=['Mentor']).Mentor
        fields = ['id', 'full_name', 'phone', 'is_active']
        read_only_fields = fields


class UserWithRoleSerializer(serializers.ModelSerializer):
    """Сериализатор пользователя с ролью и профилем ментора"""
    mentor_profile = UserMentorProfileSerializer(read_only=True, allow_null=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = __import__('accounts.models', fromlist=['User']).User
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'role', 'role_display', 'mentor_profile',
            'date_joined', 'last_login', 'is_active'
        ]
        read_only_fields = fields


class UserAttendanceSerializer(serializers.ModelSerializer):
    """Сериализатор приходов/уходов пользователя через mentor_profile"""
    mentor_name = serializers.CharField(source='mentor.full_name', read_only=True)

    class Meta:
        model = MentorAttendance
        fields = [
            'id', 'mentor_name', 'visit_date',
            'check_in', 'check_out', 'work_duration_minutes',
            'device_model', 'is_from_different_device',
            'is_archived', 'is_cancelled', 'cancelled_at',
        ]
        read_only_fields = fields


class TodayAttendanceSerializer(serializers.ModelSerializer):
    """Сериализатор посещений за сегодня"""
    mentor = MentorShortForAttendanceSerializer(read_only=True)
    user_info = serializers.SerializerMethodField()
    device_model_display = serializers.CharField(source='get_device_model', read_only=True)

    class Meta:
        model = MentorAttendance
        fields = [
            'id', 'mentor', 'user_info', 'visit_date',
            'check_in', 'check_out', 'work_duration_minutes',
            'device_model', 'device_model_display',
            'is_from_different_device', 'is_archived', 'is_cancelled',
        ]
        read_only_fields = fields

    def get_user_info(self, obj):
        """Возвращает информацию о привязанном пользователе, если есть"""
        try:
            user = __import__('accounts.models', fromlist=['User']).User.objects.get(mentor_profile=obj.mentor)
            return {
                'id': str(user.id),
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': user.role,
            }
        except __import__('accounts.models', fromlist=['User']).User.DoesNotExist:
            return None


# ==================== CANCEL/ARCHIVE SERIALIZERS ====================

class MentorAttendanceCancelSerializer(serializers.Serializer):
    """Сериализатор для отмены посещения"""
    cancellation_note = serializers.CharField(
        max_length=500, required=False, allow_blank=True,
        help_text="Причина отмены"
    )


class MentorAttendanceArchiveSerializer(serializers.Serializer):
    """Сериализатор для архивации посещения"""
    pass


class MentorAttendanceStatsSerializer(serializers.Serializer):
    """Статистика посещений ментора"""
    mentor_id = serializers.UUIDField()
    mentor_name = serializers.CharField()
    total_days = serializers.IntegerField(help_text="Всего дней посещений")
    total_check_ins = serializers.IntegerField(help_text="Всего отметок прихода")
    total_check_outs = serializers.IntegerField(help_text="Всего отметок ухода")
    avg_work_duration_minutes = serializers.FloatField(
        allow_null=True,
        help_text="Средняя длительность работы (мин)"
    )
    total_work_duration_minutes = serializers.IntegerField(
        allow_null=True,
        help_text="Общая длительность работы (мин)"
    )


# ==================== MENTOR QR TOKEN SERIALIZERS ====================

class MentorQRTokenSerializer(serializers.ModelSerializer):
    """Сериализатор QR-токена для ментора (ответ)"""
    qr_url = serializers.SerializerMethodField(help_text="Полный URL для QR-кода")
    mentor_name = serializers.CharField(source='mentor.full_name', read_only=True)

    class Meta:
        model = MentorQRToken
        fields = ['id', 'token', 'mentor_id', 'mentor_name', 'qr_url', 'expires_at', 'is_used']
        read_only_fields = fields

    def get_qr_url(self, obj) -> str:
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(f'/api/attendance/mentor-attendance/scan/{obj.token}/')
        return f'/api/attendance/mentor-attendance/scan/{obj.token}/'


class MentorQRTokenCreateSerializer(serializers.Serializer):
    """Сериализатор для создания QR-токена менеджером"""
    mentor_id = serializers.UUIDField(help_text="ID ментора, для которого создаётся QR")


class MentorCheckInSerializer(serializers.Serializer):
    """Сериализатор для отметки прихода ментора"""
    device_fingerprint = serializers.CharField(
        max_length=500, required=False, allow_blank=True,
        help_text="Отпечаток устройства (User-Agent или generated)"
    )


class MentorCheckOutSerializer(serializers.Serializer):
    """Сериализатор для отметки ухода ментора"""
    device_fingerprint = serializers.CharField(
        max_length=500, required=False, allow_blank=True,
        help_text="Отпечаток устройства (должен совпадать с check_in)"
    )
