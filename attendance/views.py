from rest_framework import status, generics, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from attendance.models import Attendance, Lesson, MentorAttendance, MentorQRToken
from attendance.serializers import (
    AttendanceListSerializer,
    AttendanceCreateSerializer,
    AttendanceUpdateSerializer,
    AttendanceBulkCreateSerializer,
    LessonListSerializer,
    LessonDetailSerializer,
    LessonCreateSerializer,
    LessonUpdateSerializer,
    MentorAttendanceListSerializer,
    MentorAttendanceDetailSerializer,
    MentorAttendanceStatsSerializer,
    MentorQRTokenSerializer,
    MentorQRTokenCreateSerializer,
    MentorCheckInSerializer,
    MentorCheckOutSerializer,
    UserWithRoleSerializer,
    UserAttendanceSerializer,
    TodayAttendanceSerializer,
    MentorAttendanceCancelSerializer,
    MentorAttendanceArchiveSerializer,
)
from accounts.models import User


class AttendancePagination(PageNumberPagination):
    """Пагинация для посещаемости"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


@extend_schema(
    tags=['attendance'],
    summary='Список посещаемости',
    description='Получение списка записей посещаемости с фильтрацией и пагинацией',
    parameters=[
        OpenApiParameter('student', OpenApiTypes.UUID, description='ID студента'),
        OpenApiParameter('group', OpenApiTypes.UUID, description='ID группы'),
        OpenApiParameter('enrollment', OpenApiTypes.UUID, description='ID зачисления'),
        OpenApiParameter('lesson_date', OpenApiTypes.DATE, description='Дата занятия'),
        OpenApiParameter('lesson_date__gte', OpenApiTypes.DATE, description='Дата от (включительно)'),
        OpenApiParameter('lesson_date__lte', OpenApiTypes.DATE, description='Дата до (включительно)'),
        OpenApiParameter('status', OpenApiTypes.STR, description='Статус (present/absent/late/trial)'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-lesson_date, lesson_date, -marked_at)'),
    ],
    responses={
        200: AttendanceListSerializer(many=True),
        401: OpenApiTypes.OBJECT
    }
)
class AttendanceListView(generics.ListAPIView):
    """Список записей посещаемости с фильтрацией"""
    serializer_class = AttendanceListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = AttendancePagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'group', 'enrollment', 'lesson', 'lesson_date', 'status']
    ordering_fields = ['lesson_date', 'marked_at', 'student__last_name']
    ordering = ['-lesson_date']

    def get_queryset(self):
        return Attendance.objects.select_related(
            'student', 'group', 'enrollment', 'marked_by',
            'enrollment__student', 'group__course', 'group__mentor'
        ).all()


@extend_schema(
    tags=['attendance'],
    summary='Создание записи посещаемости',
    description='Создание новой записи посещаемости для студента',
    request=AttendanceCreateSerializer,
    responses={
        201: AttendanceListSerializer,
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Зачисленный студент',
            value={
                'enrollment_id': 'uuid-зачисления',
                'student_id': 'uuid-студента',
                'group_id': 'uuid-группы',
                'lesson_date': '2024-03-19',
                'status': 'present',
                'note': ''
            },
            status_codes=[201]
        ),
        OpenApiExample(
            'Пробное занятие',
            value={
                'student_id': 'uuid-студента',
                'group_id': 'uuid-группы',
                'lesson_date': '2024-03-19',
                'status': 'trial',
                'note': 'Понравилось, хочет продолжить'
            },
            status_codes=[201]
        )
    ]
)
class AttendanceCreateView(generics.CreateAPIView):
    """Создание записи посещаемости"""
    serializer_class = AttendanceCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(marked_by=self.request.user)


@extend_schema(
    tags=['attendance'],
    summary='Получение записи посещаемости',
    description='Получение детальной информации о записи посещаемости',
    responses={
        200: AttendanceListSerializer,
        404: OpenApiTypes.OBJECT
    }
)
class AttendanceDetailView(generics.RetrieveAPIView):
    """Детальная информация о записи посещаемости"""
    serializer_class = AttendanceListSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Attendance.objects.select_related(
            'student', 'group', 'enrollment', 'marked_by'
        ).all()


@extend_schema(
    tags=['attendance'],
    summary='Обновление записи посещаемости',
    description='Обновление существующей записи посещаемости',
    request=AttendanceUpdateSerializer,
    responses={
        200: AttendanceListSerializer,
        400: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Изменение статуса',
            value={
                'status': 'late',
                'note': 'Опоздал на 15 минут'
            },
            status_codes=[200]
        )
    ]
)
class AttendanceUpdateView(generics.UpdateAPIView):
    """Обновление записи посещаемости"""
    serializer_class = AttendanceUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Attendance.objects.all()

    def perform_update(self, serializer):
        serializer.save(marked_by=self.request.user)


@extend_schema(
    tags=['attendance'],
    summary='Удаление записи посещаемости',
    description='Удаление записи посещаемости (только для автора или администратора)',
    responses={
        204: None,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT
    }
)
class AttendanceDeleteView(generics.DestroyAPIView):
    """Удаление записи посещаемости"""
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Attendance.objects.all()

    def perform_destroy(self, instance):
        # Проверка прав: только автор или администратор/директор может удалить
        user = self.request.user
        if user.role not in [User.Role.ADMIN, User.Role.DIRECTOR]:
            if instance.marked_by != user:
                self.permission_denied(
                    self.request,
                    message='Только автор записи или администратор может удалить посещаемость'
                )
        instance.delete()


@extend_schema(
    tags=['attendance'],
    summary='Массовое создание записей посещаемости',
    description='Массовое создание записей посещаемости для группы на одну дату',
    request=AttendanceBulkCreateSerializer,
    responses={
        201: AttendanceListSerializer(many=True),
        400: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT
    },
    examples=[
        OpenApiExample(
            'Посещаемость группы',
            value={
                'group_id': 'uuid-группы',
                'lesson_date': '2024-03-19',
                'attendances': [
                    {'student_id': 'uuid-1', 'status': 'present', 'note': ''},
                    {'student_id': 'uuid-2', 'status': 'absent', 'note': 'Болеет'},
                    {'student_id': 'uuid-3', 'status': 'late', 'note': 'Опоздал'}
                ]
            },
            status_codes=[201]
        )
    ]
)
class AttendanceBulkCreateView(APIView):
    """Массовое создание записей посещаемости"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AttendanceBulkCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        attendances = serializer.save()
        
        return Response(
            AttendanceListSerializer(attendances, many=True).data,
            status=status.HTTP_201_CREATED
        )


@extend_schema(
    tags=['attendance'],
    summary='Статистика посещаемости группы',
    description='Получение статистики посещаемости для группы за период',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, required=True, description='ID группы'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, required=True, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, required=True, description='Дата до'),
    ],
    responses={
        200: OpenApiTypes.OBJECT,
        400: OpenApiTypes.OBJECT
    }
)
class AttendanceStatsView(APIView):
    """Статистика посещаемости"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from django.db.models import Count, Q
        
        group_id = request.query_params.get('group')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if not all([group_id, date_from, date_to]):
            return Response(
                {'detail': 'Необходимо указать group, date_from и date_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = Attendance.objects.filter(
            group_id=group_id,
            lesson_date__gte=date_from,
            lesson_date__lte=date_to
        )

        stats = {
            'total': queryset.count(),
            'present': queryset.filter(status=Attendance.Status.PRESENT).count(),
            'absent': queryset.filter(status=Attendance.Status.ABSENT).count(),
            'late': queryset.filter(status=Attendance.Status.LATE).count(),
            'trial': queryset.filter(status=Attendance.Status.TRIAL).count(),
        }
        
        # Процент посещаемости
        if stats['total'] > 0:
            stats['attendance_rate'] = round(
                (stats['present'] + stats['late']) / stats['total'] * 100, 2
            )
        else:
            stats['attendance_rate'] = 0

        return Response(stats)


# ==================== LESSON VIEWS ====================

@extend_schema(
    tags=['lessons'],
    summary='Список занятий',
    description='Получение списка занятий с фильтрацией',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, description='ID группы'),
        OpenApiParameter('mentor', OpenApiTypes.UUID, description='ID ментора'),
        OpenApiParameter('status', OpenApiTypes.STR, description='Статус занятия'),
        OpenApiParameter('scheduled_at__gte', OpenApiTypes.DATETIME, description='Дата от'),
        OpenApiParameter('scheduled_at__lte', OpenApiTypes.DATETIME, description='Дата до'),
    ],
)
class LessonListView(generics.ListAPIView):
    serializer_class = LessonListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = AttendancePagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['scheduled_at', 'status']
    ordering = ['-scheduled_at']

    def get_queryset(self):
        qs = Lesson.objects.select_related('group', 'group__course', 'mentor').all()
        
        user = self.request.user
        if user.role == 'mentor' and user.mentor_profile:
            qs = qs.filter(mentor=user.mentor_profile)
        
        group = self.request.query_params.get('group')
        if group:
            qs = qs.filter(group_id=group)
        mentor = self.request.query_params.get('mentor')
        if mentor:
            qs = qs.filter(mentor_id=mentor)
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        scheduled_gte = self.request.query_params.get('scheduled_at__gte')
        if scheduled_gte:
            qs = qs.filter(scheduled_at__gte=scheduled_gte)
        scheduled_lte = self.request.query_params.get('scheduled_at__lte')
        if scheduled_lte:
            qs = qs.filter(scheduled_at__lte=scheduled_lte)
        return qs


@extend_schema(tags=['lessons'], summary='Создание занятия')
class LessonCreateView(generics.CreateAPIView):
    serializer_class = LessonCreateSerializer
    permission_classes = [IsAuthenticated]


@extend_schema(tags=['lessons'], summary='Детали занятия')
class LessonDetailView(generics.RetrieveAPIView):
    serializer_class = LessonDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Lesson.objects.select_related('group', 'group__course', 'mentor').all()


@extend_schema(tags=['lessons'], summary='Обновление занятия')
class LessonUpdateView(generics.UpdateAPIView):
    serializer_class = LessonUpdateSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Lesson.objects.all()


@extend_schema(tags=['lessons'], summary='Удаление занятия')
class LessonDeleteView(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        return Lesson.objects.all()


@extend_schema(
    tags=['lessons'],
    summary='Автогенерация занятий из расписания',
    description='Генерирует занятия на указанный период из шаблонов расписания групп',
    request=OpenApiTypes.OBJECT,
)
class LessonAutoGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from groups.models import Schedule, Group

        group_id = request.data.get('group_id')
        date_from = request.data.get('date_from')

        if not date_from:
            return Response(
                {'detail': 'Необходимо указать date_from'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from datetime import date as date_type, datetime
        try:
            date_from = date_type.fromisoformat(date_from)
        except (ValueError, TypeError):
            return Response(
                {'detail': 'Неверный формат даты. Используйте YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        schedules = Schedule.objects.filter(is_active=True)
        if group_id:
            schedules = schedules.filter(group_id=group_id)

        group_end_dates = {}
        if group_id:
            try:
                group = Group.objects.select_related('course').get(id=group_id)
                if group.course.duration_months:
                    from dateutil.relativedelta import relativedelta
                    group_end_dates[str(group_id)] = date_from + relativedelta(months=group.course.duration_months)
            except Group.DoesNotExist:
                pass
        else:
            from dateutil.relativedelta import relativedelta
            for schedule in schedules.select_related('group', 'group__course'):
                gid = str(schedule.group_id)
                if schedule.group.course.duration_months and gid not in group_end_dates:
                    group_end_dates[gid] = date_from + relativedelta(months=schedule.group.course.duration_months)

        day_map = {
            'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
            'friday': 4, 'saturday': 5, 'sunday': 6,
        }

        created_count = 0
        skipped_count = 0
        from datetime import timedelta

        max_possible_date = date_from + timedelta(days=365)
        current = date_from
        while current <= max_possible_date:
            if group_end_dates and all(current > end_date for end_date in group_end_dates.values()):
                break

            for schedule in schedules.select_related('group', 'group__mentor'):
                gid = str(schedule.group_id)
                if gid in group_end_dates and current > group_end_dates[gid]:
                    continue

                day_num = day_map.get(schedule.day_of_week)
                if day_num is not None and current.weekday() == day_num:
                    if schedule.valid_until and current > schedule.valid_until:
                        continue

                    scheduled_dt = datetime.combine(current, schedule.start_time)

                    if Lesson.objects.filter(
                        group=schedule.group,
                        scheduled_at=scheduled_dt
                    ).exists():
                        skipped_count += 1
                        continue

                    Lesson.objects.create(
                        group=schedule.group,
                        mentor=schedule.group.mentor,
                        scheduled_at=scheduled_dt,
                        duration_minutes=schedule.duration_minutes,
                        status=Lesson.Status.SCHEDULED,
                    )
                    created_count += 1

            current += timedelta(days=1)

        return Response({
            'created': created_count,
            'skipped': skipped_count,
        }, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['lessons'],
    summary='Массовая отметка посещаемости по занятию',
    description='Ментор отмечает посещаемость всех учеников за одно занятие',
)
class LessonAttendanceBulkView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        from django.utils import timezone

        try:
            lesson = Lesson.objects.select_related('group', 'mentor').get(id=id)
        except Lesson.DoesNotExist:
            return Response({'detail': 'Занятие не найдено'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if user.role == 'mentor' and user.mentor_profile:
            if lesson.mentor != user.mentor_profile:
                return Response({'detail': 'Вы не ведёте это занятие'}, status=status.HTTP_403_FORBIDDEN)

        attendances_data = request.data.get('attendances', [])
        if not attendances_data:
            return Response({'detail': 'Необходимо передать attendances'}, status=status.HTTP_400_BAD_REQUEST)

        from groups.models import Enrollment
        enrollments = Enrollment.objects.filter(
            group=lesson.group,
            status=Enrollment.Status.ACTIVE
        ).select_related('student')

        enrollment_map = {str(e.student.id): e for e in enrollments}

        created = []
        updated = []
        errors = {}

        for i, item in enumerate(attendances_data):
            student_id = str(item.get('student_id', ''))
            att_status = item.get('status', 'present')
            note = item.get('note', '')
            grade = item.get('grade')

            if student_id not in enrollment_map:
                errors[f'attendances_{i}'] = 'Студент не зачислен в группу'
                continue

            enrollment = enrollment_map[student_id]

            attendance, was_created = Attendance.objects.update_or_create(
                lesson=lesson,
                enrollment=enrollment,
                student=enrollment.student,
                group=lesson.group,
                lesson_date=lesson.scheduled_at.date(),
                defaults={
                    'status': att_status,
                    'note': note,
                    'grade': grade,
                    'marked_by': user,
                }
            )

            if was_created:
                created.append(str(attendance.id))
            else:
                updated.append(str(attendance.id))

        lesson.status = Lesson.Status.COMPLETED
        lesson.save(update_fields=['status', 'updated_at'])

        return Response({
            'created': len(created),
            'updated': len(updated),
            'errors': errors if errors else None,
        }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['lessons'],
    summary='Перенос занятия',
    description='Перенос занятия на другую дату',
)
class LessonRescheduleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        from django.utils import timezone
        from attendance.serializers import LessonRescheduleSerializer

        try:
            lesson = Lesson.objects.get(id=id)
        except Lesson.DoesNotExist:
            return Response({'detail': 'Занятие не найдено'}, status=status.HTTP_404_NOT_FOUND)

        serializer = LessonRescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_date = serializer.validated_data['new_date']

        if not lesson.is_rescheduled:
            lesson.rescheduled_from_date = lesson.scheduled_at

        lesson.scheduled_at = new_date
        lesson.is_rescheduled = True
        lesson.save(update_fields=['scheduled_at', 'is_rescheduled', 'rescheduled_from_date', 'updated_at'])

        return Response(LessonDetailSerializer(lesson).data)


@extend_schema(
    tags=['lessons'],
    summary='Отмена занятия',
    description='Отмена занятия',
)
class LessonCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        try:
            lesson = Lesson.objects.get(id=id)
        except Lesson.DoesNotExist:
            return Response({'detail': 'Занятие не найдено'}, status=status.HTTP_404_NOT_FOUND)

        lesson.status = Lesson.Status.CANCELLED
        lesson.save(update_fields=['status', 'updated_at'])

        return Response(LessonDetailSerializer(lesson).data)


@extend_schema(
    tags=['lessons'],
    summary='Замена ментора на занятии',
    description='Назначить ментора-заменителя или внешнего человека',
)
class LessonSubstituteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        from attendance.serializers import LessonSubstituteSerializer

        try:
            lesson = Lesson.objects.get(id=id)
        except Lesson.DoesNotExist:
            return Response({'detail': 'Занятие не найдено'}, status=status.HTTP_404_NOT_FOUND)

        serializer = LessonSubstituteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        substitute_mentor_id = serializer.validated_data.get('substitute_mentor_id')
        substitute_mentor_name = serializer.validated_data.get('substitute_mentor_name', '')

        if substitute_mentor_id:
            from people.models import Mentor
            try:
                mentor = Mentor.objects.get(id=substitute_mentor_id)
                lesson.substitute_mentor = mentor
                lesson.substitute_mentor_name = ''
            except Mentor.DoesNotExist:
                return Response({'detail': 'Ментор не найден'}, status=status.HTTP_404_NOT_FOUND)
        else:
            lesson.substitute_mentor = None
            lesson.substitute_mentor_name = substitute_mentor_name

        lesson.save(update_fields=['substitute_mentor', 'substitute_mentor_name', 'updated_at'])

        return Response(LessonDetailSerializer(lesson).data)


@extend_schema(
    tags=['lessons'],
    summary='Статистика занятий группы',
    description='Количество перенесённых, отменённых, заменённых занятий',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, required=True, description='ID группы'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
    ],
)
class LessonStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        group_id = request.query_params.get('group')
        if not group_id:
            return Response({'detail': 'Необходимо указать group'}, status=status.HTTP_400_BAD_REQUEST)

        qs = Lesson.objects.filter(group_id=group_id)

        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(scheduled_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(scheduled_at__date__lte=date_to)

        return Response({
            'total': qs.count(),
            'rescheduled': qs.filter(is_rescheduled=True).count(),
            'cancelled': qs.filter(status=Lesson.Status.CANCELLED).count(),
            'substituted': qs.exclude(substitute_mentor__isnull=True, substitute_mentor_name='').count(),
        })


@extend_schema(
    tags=['attendance'],
    summary='Расширенная статистика посещаемости',
    description='Процент по ученику, по группе, алерты (3+ пропуска подряд)',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, required=True, description='ID группы'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до'),
    ],
)
class AttendanceExtendedStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        group_id = request.query_params.get('group')
        if not group_id:
            return Response({'detail': 'Необходимо указать group'}, status=status.HTTP_400_BAD_REQUEST)

        from groups.models import Enrollment
        enrollments = Enrollment.objects.filter(
            group_id=group_id,
            status=Enrollment.Status.ACTIVE
        ).select_related('student')

        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        attendances_qs = Attendance.objects.filter(group_id=group_id)
        if date_from:
            attendances_qs = attendances_qs.filter(lesson_date__gte=date_from)
        if date_to:
            attendances_qs = attendances_qs.filter(lesson_date__lte=date_to)

        student_stats = []
        alerts = []

        for enrollment in enrollments:
            student_attendances = attendances_qs.filter(
                enrollment=enrollment
            ).order_by('lesson_date')

            total = student_attendances.count()
            present = student_attendances.filter(status__in=['present', 'late']).count()
            absent = student_attendances.filter(status='absent').count()
            pct = round(present / total * 100, 1) if total > 0 else None

            consecutive_absent = 0
            max_consecutive = 0
            for att in student_attendances:
                if att.status == 'absent':
                    consecutive_absent += 1
                    max_consecutive = max(max_consecutive, consecutive_absent)
                else:
                    consecutive_absent = 0

            if max_consecutive >= 3:
                alerts.append({
                    'student_id': str(enrollment.student.id),
                    'student_name': f"{enrollment.student.last_name} {enrollment.student.first_name}",
                    'consecutive_absent': max_consecutive,
                    'message': f'Ученик пропустил {max_consecutive} занятий подряд',
                })

            student_stats.append({
                'student_id': str(enrollment.student.id),
                'student_name': f"{enrollment.student.last_name} {enrollment.student.first_name}",
                'total': total,
                'present': present,
                'absent': absent,
                'attendance_rate': pct,
            })

        total_all = sum(s['total'] for s in student_stats)
        present_all = sum(s['present'] for s in student_stats)
        group_rate = round(present_all / total_all * 100, 1) if total_all > 0 else None

        return Response({
            'group_attendance_rate': group_rate,
            'students': student_stats,
            'alerts': alerts,
        })


@extend_schema(
    tags=['attendance'],
    summary='Журнал посещаемости группы',
    description='Матрица: строки — ученики, столбцы — даты занятий. Значения — статус посещаемости.',
    parameters=[
        OpenApiParameter('group', OpenApiTypes.UUID, required=True, description='ID группы'),
        OpenApiParameter('date_from', OpenApiTypes.DATE, required=True, description='Дата от'),
        OpenApiParameter('date_to', OpenApiTypes.DATE, required=True, description='Дата до'),
    ],
)
class AttendanceJournalView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from groups.models import Enrollment

        group_id = request.query_params.get('group')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if not all([group_id, date_from, date_to]):
            return Response({'detail': 'Необходимо указать group, date_from и date_to'}, status=status.HTTP_400_BAD_REQUEST)

        enrollments = Enrollment.objects.filter(
            group_id=group_id,
            status=Enrollment.Status.ACTIVE,
        ).select_related('student').order_by('student__last_name', 'student__first_name')

        lessons = Lesson.objects.filter(
            group_id=group_id,
            scheduled_at__date__gte=date_from,
            scheduled_at__date__lte=date_to,
        ).order_by('scheduled_at')

        lesson_dates_map = {}
        for l in lessons:
            date_str = l.scheduled_at.date().isoformat()
            lesson_dates_map[date_str] = {
                'lesson_id': str(l.id),
                'status': l.status,
                'is_rescheduled': l.is_rescheduled,
                'substitute_mentor_name_display': l.substitute_mentor_name or (l.substitute_mentor.full_name if l.substitute_mentor else ''),
            }

        lesson_dates = list(lesson_dates_map.keys())

        attendance_map = {}
        attendances = Attendance.objects.filter(
            group_id=group_id,
            lesson_date__gte=date_from,
            lesson_date__lte=date_to,
        ).select_related('enrollment', 'student')

        for att in attendances:
            student_id = str(att.student_id)
            date_str = att.lesson_date.isoformat()
            attendance_map[(student_id, date_str)] = {
                'status': att.status,
                'grade': att.grade,
                'note': att.note,
                'attendance_id': str(att.id),
            }

        students = []
        for enrollment in enrollments:
            sid = str(enrollment.student.id)
            student_name = f"{enrollment.student.last_name} {enrollment.student.first_name}"
            cells = {}
            for date_str in lesson_dates:
                key = (sid, date_str)
                if key in attendance_map:
                    cells[date_str] = attendance_map[key]
                else:
                    cells[date_str] = None
            students.append({
                'student_id': sid,
                'student_name': student_name,
                'cells': cells,
            })

        return Response({
            'group_id': group_id,
            'date_from': date_from,
            'date_to': date_to,
            'lesson_dates': lesson_dates,
            'lessons_info': lesson_dates_map,
            'students': students,
        })


# ==================== MENTOR ATTENDANCE VIEWS ====================

import uuid
import hashlib
from datetime import timedelta
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import generics, filters
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Avg
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from people.models import Mentor


# ---------- Manager: List & Stats ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Список посещений менторов',
    description='Получение списка всех посещений менторов с фильтрацией',
    parameters=[
        OpenApiParameter('mentor', OpenApiTypes.UUID, description='ID ментора'),
        OpenApiParameter('visit_date', OpenApiTypes.DATE, description='Дата посещения'),
        OpenApiParameter('visit_date__gte', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('visit_date__lte', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('has_check_in', OpenApiTypes.BOOL, description='Отмечен приход'),
        OpenApiParameter('has_check_out', OpenApiTypes.BOOL, description='Отмечен уход'),
        OpenApiParameter('is_archived', OpenApiTypes.BOOL, description='В архиве'),
        OpenApiParameter('is_cancelled', OpenApiTypes.BOOL, description='Отменено'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-visit_date, -check_in)'),
    ],
    responses={200: MentorAttendanceListSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class MentorAttendanceListView(generics.ListAPIView):
    """Список посещений менторов (для менеджеров)"""
    serializer_class = MentorAttendanceListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = AttendancePagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['mentor', 'visit_date']
    ordering_fields = ['visit_date', 'check_in', 'check_out']
    ordering = ['-visit_date', '-check_in']

    def get_queryset(self):
        queryset = MentorAttendance.objects.select_related('mentor', 'cancelled_by').all()

        # По умолчанию скрываем архивные, если не запрошены явно
        is_archived_param = self.request.query_params.get('is_archived')
        if is_archived_param is None:
            queryset = queryset.filter(is_archived=False)
        elif is_archived_param == 'true':
            queryset = queryset.filter(is_archived=True)

        # Фильтры по диапазону дат
        date_gte = self.request.query_params.get('visit_date__gte')
        date_lte = self.request.query_params.get('visit_date__lte')
        if date_gte:
            queryset = queryset.filter(visit_date__gte=date_gte)
        if date_lte:
            queryset = queryset.filter(visit_date__lte=date_lte)

        # Фильтр: отмечен приход/уход
        has_check_in = self.request.query_params.get('has_check_in')
        if has_check_in == 'true':
            queryset = queryset.filter(check_in__isnull=False)
        elif has_check_in == 'false':
            queryset = queryset.filter(check_in__isnull=True)

        has_check_out = self.request.query_params.get('has_check_out')
        if has_check_out == 'true':
            queryset = queryset.filter(check_out__isnull=False)
        elif has_check_out == 'false':
            queryset = queryset.filter(check_out__isnull=True)

        # Фильтр: отменённые
        is_cancelled_param = self.request.query_params.get('is_cancelled')
        if is_cancelled_param == 'true':
            queryset = queryset.filter(cancelled_by__isnull=False)
        elif is_cancelled_param == 'false':
            queryset = queryset.filter(cancelled_by__isnull=True)

        # Фильтр: другое устройство
        is_different_device = self.request.query_params.get('is_from_different_device')
        if is_different_device == 'true':
            queryset = queryset.filter(is_from_different_device=True)
        elif is_different_device == 'false':
            queryset = queryset.filter(is_from_different_device=False)

        return queryset


@extend_schema(
    tags=['mentor-attendance'],
    summary='Статистика посещений менторов',
    description='Статистика по посещениям менторов за период',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от', required=True),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до', required=True),
        OpenApiParameter('mentor', OpenApiTypes.UUID, description='ID ментора (опционально)'),
    ],
    responses={200: MentorAttendanceStatsSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class MentorAttendanceStatsView(APIView):
    """Статистика посещений менторов"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        mentor_id = request.query_params.get('mentor')

        if not all([date_from, date_to]):
            return Response(
                {'detail': 'Необходимо указать date_from и date_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = MentorAttendance.objects.filter(
            visit_date__gte=date_from,
            visit_date__lte=date_to
        )

        if mentor_id:
            queryset = queryset.filter(mentor_id=mentor_id)

        # Группировка по ментору
        mentor_ids = queryset.values_list('mentor_id', flat=True).distinct()
        stats = []

        for mid in mentor_ids:
            mentor_qs = queryset.filter(mentor_id=mid)
            mentor = Mentor.objects.get(id=mid)

            durations = []
            check_in_times = []
            different_device_count = 0
            only_check_in_days = 0
            no_check_in_days = 0
            full_days = 0

            for att in mentor_qs:
                if att.work_duration_minutes is not None:
                    durations.append(att.work_duration_minutes)

                if att.check_in:
                    check_in_times.append(att.check_in)
                else:
                    no_check_in_days += 1

                if att.check_in and not att.check_out:
                    only_check_in_days += 1

                if att.check_in and att.check_out:
                    full_days += 1

                if att.is_from_different_device:
                    different_device_count += 1

            # Среднее время прихода
            avg_check_in = None
            if check_in_times:
                total_minutes = sum(t.hour * 60 + t.minute + t.second / 60 for t in check_in_times)
                avg_minutes = total_minutes / len(check_in_times)
                avg_hours = int(avg_minutes // 60) % 24
                avg_mins = int(avg_minutes % 60)
                avg_check_in = f"{avg_hours:02d}:{avg_mins:02d}"

            # Самый ранний приход
            earliest_check_in = None
            if check_in_times:
                earliest = min(check_in_times)
                earliest_check_in = f"{earliest.hour:02d}:{earliest.minute:02d}"

            # Самый поздний приход
            latest_check_in = None
            if check_in_times:
                latest = max(check_in_times)
                latest_check_in = f"{latest.hour:02d}:{latest.minute:02d}"

            total_days = mentor_qs.count()
            attendance_rate = round((full_days / total_days) * 100, 1) if total_days > 0 else 0

            stats.append({
                'mentor_id': str(mid),
                'mentor_name': mentor.full_name,
                'total_days': total_days,
                'total_check_ins': mentor_qs.filter(check_in__isnull=False).count(),
                'total_check_outs': mentor_qs.filter(check_out__isnull=False).count(),
                'only_check_in_days': only_check_in_days,
                'no_check_in_days': no_check_in_days,
                'avg_work_duration_minutes': round(sum(durations) / len(durations), 1) if durations else None,
                'total_work_duration_minutes': sum(durations) if durations else None,
                'avg_check_in_time': avg_check_in,
                'earliest_check_in': earliest_check_in,
                'latest_check_in': latest_check_in,
                'different_device_count': different_device_count,
                'attendance_rate': attendance_rate,
            })

        return Response(stats)


@extend_schema(
    tags=['mentor-attendance'],
    summary='Сводная статистика за период',
    description='Общая сводка по посещениям менторов за период: сколько пришло, сколько ушло, проблемы и т.д.',
    parameters=[
        OpenApiParameter('date_from', OpenApiTypes.DATE, description='Дата от', required=True),
        OpenApiParameter('date_to', OpenApiTypes.DATE, description='Дата до', required=True),
    ],
    responses={200: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT}
)
class MentorAttendanceSummaryStatsView(APIView):
    """Сводная статистика по посещениям менторов"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if not all([date_from, date_to]):
            return Response(
                {'detail': 'Необходимо указать date_from и date_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = MentorAttendance.objects.filter(
            visit_date__gte=date_from,
            visit_date__lte=date_to,
            is_archived=False,
        )

        total_days = queryset.count()
        full_days = queryset.filter(check_in__isnull=False, check_out__isnull=False).count()
        only_check_in = queryset.filter(check_in__isnull=False, check_out__isnull=True).count()
        no_check_in = queryset.filter(check_in__isnull=True).count()
        different_device = queryset.filter(is_from_different_device=True).count()
        cancelled = queryset.filter(cancelled_by__isnull=False).count()

        durations = []
        lateness_minutes = []
        for att in queryset.filter(check_in__isnull=False):
            if att.work_duration_minutes is not None:
                durations.append(att.work_duration_minutes)
            
            # Calculate lateness: compare check_in with scheduled start time
            if att.check_in and att.mentor:
                # Get mentor's active groups
                from groups.models import Group
                mentor_groups = Group.objects.filter(
                    mentor=att.mentor,
                    status=Group.Status.ACTIVE
                )
                
                # Get day of week for visit_date
                day_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
                day_of_week = day_names[att.visit_date.weekday()]
                
                # Find earliest scheduled start time for this day across all groups
                earliest_start = None
                for group in mentor_groups:
                    schedule = group.schedule or []
                    for entry in schedule:
                        if entry.get('day') == day_of_week:
                            time_str = entry.get('time', '')
                            if time_str:
                                try:
                                    parts = time_str.split(':')
                                    hour = int(parts[0])
                                    minute = int(parts[1]) if len(parts) > 1 else 0
                                    start_minutes = hour * 60 + minute
                                    if earliest_start is None or start_minutes < earliest_start:
                                        earliest_start = start_minutes
                                except (ValueError, IndexError):
                                    pass
                
                # Calculate lateness in minutes
                if earliest_start is not None:
                    check_in_minutes = att.check_in.hour * 60 + att.check_in.minute
                    lateness = check_in_minutes - earliest_start
                    if lateness > 0:  # Only count if actually late
                        lateness_minutes.append(lateness)

        avg_duration = round(sum(durations) / len(durations), 1) if durations else None
        
        # Average lateness in minutes
        avg_lateness = round(sum(lateness_minutes) / len(lateness_minutes), 1) if lateness_minutes else None

        from django.db.models import Count
        mentors_only_check_in = list(queryset.filter(
            check_in__isnull=False, check_out__isnull=True
        ).values('mentor__full_name').annotate(
            count=Count('id')
        ).order_by('-count')[:5])

        mentors_different_device = list(queryset.filter(
            is_from_different_device=True
        ).values('mentor__full_name').annotate(
            count=Count('id')
        ).order_by('-count')[:5])

        return Response({
            'total_days': total_days,
            'full_days': full_days,
            'only_check_in': only_check_in,
            'no_check_in': no_check_in,
            'different_device': different_device,
            'cancelled': cancelled,
            'avg_work_duration_minutes': avg_duration,
            'avg_lateness_minutes': avg_lateness,
            'attendance_rate': round((full_days / total_days) * 100, 1) if total_days > 0 else 0,
            'mentors_only_check_in': mentors_only_check_in,
            'mentors_different_device': mentors_different_device,
        })


# ---------- Manager: Cancel & Archive ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Отменить посещение (директор/админ)',
    description='Отметить посещение как отменённое. Только director/admin.',
    request=MentorAttendanceCancelSerializer,
    responses={200: MentorAttendanceDetailSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class MentorAttendanceCancelView(APIView):
    """Отмена посещения (только director/admin)"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        user = request.user

        # Только director/admin
        if user.role not in [User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только руководитель или администратор могут отменять посещения'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            attendance = MentorAttendance.objects.select_related('mentor').get(id=id)
        except MentorAttendance.DoesNotExist:
            return Response(
                {'detail': 'Посещение не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        if attendance.is_cancelled:
            return Response(
                {'detail': 'Посещение уже отменено'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = MentorAttendanceCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        attendance.cancelled_by = user
        attendance.cancelled_at = timezone.now()
        attendance.cancellation_note = serializer.validated_data.get('cancellation_note', '')
        attendance.save(update_fields=['cancelled_by', 'cancelled_at', 'cancellation_note', 'updated_at'])

        response_serializer = MentorAttendanceDetailSerializer(attendance)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['mentor-attendance'],
    summary='Архивировать/разархивировать посещение',
    description='Скрыть посещение в архив или вернуть обратно. manager/director/admin.',
    request=MentorAttendanceArchiveSerializer,
    responses={200: MentorAttendanceDetailSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class MentorAttendanceArchiveView(APIView):
    """Архивация посещения (manager/director/admin)"""
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        user = request.user

        # manager/director/admin
        if user.role not in [User.Role.MANAGER, User.Role.DIRECTOR, User.Role.ADMIN]:
            return Response(
                {'detail': 'Только менеджеры и руководители могут архивировать посещения'},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            attendance = MentorAttendance.objects.select_related('mentor').get(id=id)
        except MentorAttendance.DoesNotExist:
            return Response(
                {'detail': 'Посещение не найдено'},
                status=status.HTTP_404_NOT_FOUND
            )

        attendance.is_archived = not attendance.is_archived
        attendance.save(update_fields=['is_archived', 'updated_at'])

        response_serializer = MentorAttendanceDetailSerializer(attendance)
        return Response({
            'detail': 'Посещение в архиве' if attendance.is_archived else 'Посещение восстановлено',
            'attendance': response_serializer.data
        }, status=status.HTTP_200_OK)


# ---------- Users & Attendance endpoints ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Все пользователи с ролями и mentor_profile',
    description='Получить список всех пользователей с их ролями и привязанными профилями менторов',
    parameters=[
        OpenApiParameter('role', OpenApiTypes.STR, description='Фильтр по роли (manager/mentor/director/admin)'),
        OpenApiParameter('has_mentor_profile', OpenApiTypes.BOOL, description='Только с mentor_profile'),
        OpenApiParameter('ordering', OpenApiTypes.STR, description='Сортировка (-date_joined, last_name, role)'),
    ],
    responses={200: UserWithRoleSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class UsersWithRolesView(generics.ListAPIView):
    """Список всех пользователей с ролями"""
    serializer_class = UserWithRoleSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['date_joined', 'last_name', 'role']
    ordering = ['last_name']

    def get_queryset(self):
        queryset = User.objects.select_related('mentor_profile').all()

        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)

        has_mentor = self.request.query_params.get('has_mentor_profile')
        if has_mentor == 'true':
            queryset = queryset.filter(mentor_profile__isnull=False)
        elif has_mentor == 'false':
            queryset = queryset.filter(mentor_profile__isnull=True)

        return queryset


@extend_schema(
    tags=['mentor-attendance'],
    summary='Приходы/уходы конкретного пользователя',
    description='Получить все посещения через mentor_profile пользователя',
    parameters=[
        OpenApiParameter('visit_date__gte', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('visit_date__lte', OpenApiTypes.DATE, description='Дата до'),
        OpenApiParameter('include_archived', OpenApiTypes.BOOL, description='Включить архивные'),
    ],
    responses={200: UserAttendanceSerializer(many=True), 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class UserAttendancesView(generics.ListAPIView):
    """Приходы/уходы конкретного пользователя"""
    serializer_class = UserAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs['user_id']

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return MentorAttendance.objects.none()

        if not user.mentor_profile:
            return MentorAttendance.objects.none()

        queryset = MentorAttendance.objects.filter(
            mentor=user.mentor_profile
        ).select_related('mentor').order_by('-visit_date', '-check_in')

        # По умолчанию скрываем архивные
        include_archived = self.request.query_params.get('include_archived')
        if include_archived != 'true':
            queryset = queryset.filter(is_archived=False)

        # Фильтры по датам
        date_gte = self.request.query_params.get('visit_date__gte')
        date_lte = self.request.query_params.get('visit_date__lte')
        if date_gte:
            queryset = queryset.filter(visit_date__gte=date_gte)
        if date_lte:
            queryset = queryset.filter(visit_date__lte=date_lte)

        return queryset


@extend_schema(
    tags=['mentor-attendance'],
    summary='Посещения за сегодня',
    description='Кто и когда отмечал приход/уход сегодня',
    responses={200: TodayAttendanceSerializer(many=True), 401: OpenApiTypes.OBJECT}
)
class TodayAttendancesView(generics.ListAPIView):
    """Посещения за сегодня"""
    serializer_class = TodayAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        today = timezone.localdate()
        return MentorAttendance.objects.filter(
            visit_date=today
        ).select_related('mentor', 'cancelled_by').order_by('-check_in')


# ---------- Mentor: My Attendance ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Мои посещения (ментор)',
    description='Получение списка посещений текущего авторизованного ментора с пагинацией и фильтрацией',
    parameters=[
        OpenApiParameter('page', OpenApiTypes.INT, description='Номер страницы'),
        OpenApiParameter('page_size', OpenApiTypes.INT, description='Размер страницы'),
        OpenApiParameter('visit_date', OpenApiTypes.DATE, description='Дата посещения'),
        OpenApiParameter('visit_date__gte', OpenApiTypes.DATE, description='Дата от'),
        OpenApiParameter('visit_date__lte', OpenApiTypes.DATE, description='Дата до'),
    ],
    responses={200: MentorAttendanceListSerializer(many=True), 401: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT}
)
class MentorMyAttendanceView(APIView):
    """Список посещений текущего ментора"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not user.mentor_profile:
            return Response(
                {'detail': 'У вашего аккаунта нет привязанного профиля ментора'},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = MentorAttendance.objects.filter(
            mentor=user.mentor_profile
        ).select_related('mentor', 'cancelled_by').order_by('-visit_date')

        visit_date = request.query_params.get('visit_date')
        if visit_date:
            queryset = queryset.filter(visit_date=visit_date)

        visit_date__gte = request.query_params.get('visit_date__gte')
        if visit_date__gte:
            queryset = queryset.filter(visit_date__gte=visit_date__gte)

        visit_date__lte = request.query_params.get('visit_date__lte')
        if visit_date__lte:
            queryset = queryset.filter(visit_date__lte=visit_date__lte)

        paginator = AttendancePagination()
        result_page = paginator.paginate_queryset(queryset, request)
        serializer = MentorAttendanceListSerializer(result_page, many=True)
        return paginator.get_paginated_response(serializer.data)


# ---------- Mentor: QR Token & Check-in/out ----------

@extend_schema(
    tags=['mentor-attendance'],
    summary='Создать QR-код для ментора (менеджер)',
    description='Менеджер создаёт одноразовый QR-токен для конкретного ментора. '
                'Токен действует 10 минут. Ментор сканирует QR со своего устройства.',
    request=MentorQRTokenCreateSerializer,
    responses={201: MentorQRTokenSerializer, 400: OpenApiTypes.OBJECT, 401: OpenApiTypes.OBJECT}
)
class MentorQRTokenCreateView(generics.CreateAPIView):
    """Создание QR-токена для ментора (только менеджеры и выше)"""
    serializer_class = MentorQRTokenSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user

        # Только менеджеры и выше
        allowed_roles = [User.Role.MANAGER, User.Role.DIRECTOR, User.Role.ADMIN]
        if user.role not in allowed_roles:
            return Response(
                {'detail': 'Только менеджеры и руководители могут создавать QR-коды'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Получаем mentor_id из тела запроса
        mentor_id = request.data.get('mentor_id')
        if not mentor_id:
            return Response(
                {'detail': 'Необходимо указать mentor_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            mentor = Mentor.objects.get(id=mentor_id)
        except Mentor.DoesNotExist:
            return Response(
                {'detail': 'Ментор не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Создаём новый токен (срок 10 минут)
        token_value = uuid.uuid4().hex
        expires_at = timezone.now() + timedelta(minutes=10)

        token = MentorQRToken.objects.create(
            mentor=mentor,
            token=token_value,
            expires_at=expires_at
        )

        serializer = MentorQRTokenSerializer(token, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['mentor-attendance'],
    summary='Сканирование QR-кода (приход/уход)',
    description='Эндпоинт с авторизацией. Проверяет, что пользователь привязан к ментору из QR. '
                'Запоминает модель устройства при первом сканировании. '
                'Первый скан = приход, второй = уход. Один день = один приход + один уход. '
                'Если устройство отличается от прихода — ставится флаг предупреждения.',
    responses={200: MentorAttendanceDetailSerializer, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
)
class MentorQRScanView(APIView):
    """Сканирование QR-кода ментора (с авторизацией)"""
    permission_classes = [IsAuthenticated]

    def get(self, request, token):
        user = request.user

        # Проверяем, что у пользователя есть mentor_profile
        if not user.mentor_profile:
            return Response(
                {'detail': 'У вашего аккаунта нет привязанного профиля ментора'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Находим токен
        try:
            qr_token = MentorQRToken.objects.select_related('mentor').get(token=token)
        except MentorQRToken.DoesNotExist:
            return Response(
                {'detail': 'QR-код не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Проверяем, что QR создан для этого ментора
        if qr_token.mentor != user.mentor_profile:
            return Response(
                {'detail': f'Этот QR-код предназначен для другого ментора: {qr_token.mentor.full_name}'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Проверяем валидность токена
        if qr_token.is_expired:
            return Response(
                {'detail': 'QR-код истёк'},
                status=status.HTTP_400_BAD_REQUEST
            )

        mentor = qr_token.mentor
        today = timezone.localdate()

        if qr_token.is_fully_used:
            attendance = MentorAttendance.objects.filter(
                mentor=mentor, visit_date=today
            ).first()
            if attendance:
                action = 'check_out' if attendance.check_out else 'check_in'
                serializer = MentorAttendanceDetailSerializer(attendance)
                return Response({
                    'action': action,
                    'attendance': serializer.data,
                    'warning': 'QR-код уже был отсканирован ранее',
                }, status=status.HTTP_200_OK)
            return Response(
                {'detail': 'QR-код уже использован'},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Определяем устройство: fingerprint (хэш UA) и модель
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        device_fp = hashlib.sha256(user_agent.encode()).hexdigest()[:32]
        device_model = self._extract_device_model(user_agent)

        if not qr_token.device_fingerprint:
            qr_token.device_fingerprint = device_fp
            qr_token.save(update_fields=['device_fingerprint'])
        elif qr_token.device_fingerprint != device_fp:
            return Response(
                {'detail': 'QR-код привязан к другому устройству'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Проверяем, есть ли уже запись за сегодня
        attendance, created = MentorAttendance.objects.get_or_create(
            mentor=mentor,
            visit_date=today
        )

        if created or attendance.check_in is None:
            attendance.check_in = timezone.now()
            attendance.device_fingerprint = device_fp
            attendance.device_model = device_model
            attendance.save(update_fields=['check_in', 'device_fingerprint', 'device_model', 'updated_at'])
            action = 'check_in'
        elif attendance.check_out is None:
            is_different_device = False
            if attendance.device_fingerprint and attendance.device_fingerprint != device_fp:
                is_different_device = True

            attendance.check_out = timezone.now()
            attendance.is_from_different_device = is_different_device
            attendance.save(update_fields=['check_out', 'is_from_different_device', 'updated_at'])
            action = 'check_out'
        else:
            return Response(
                {'detail': 'Вы уже отметили приход и уход сегодня'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Увеличиваем счётчик использования токена
        qr_token.use_count += 1
        qr_token.used_at = timezone.now()
        qr_token.save(update_fields=['use_count', 'used_at'])

        serializer = MentorAttendanceDetailSerializer(attendance)
        return Response({
            'action': action,
            'attendance': serializer.data,
            'warning': 'Посещение отмечено с другого устройства' if attendance.is_from_different_device else None,
        }, status=status.HTTP_200_OK)

    def _extract_device_model(self, user_agent):
        """Пытается извлечь модель устройства из User-Agent"""
        ua = user_agent.lower()

        # iOS устройства
        if 'iphone' in ua:
            # Попробуем найти версию
            import re
            match = re.search(r'iPhone[;\s]*(\d+[,_]\d+)?', user_agent, re.IGNORECASE)
            if match:
                return f"iPhone ({match.group(0)})"
            return 'iPhone'

        if 'ipad' in ua:
            return 'iPad'

        # Android устройства
        if 'android' in ua:
            # Попробуем найти модель
            import re
            # Паттерны для популярных моделей
            patterns = [
                r'(SM-[A-Z]\d+[A-Z]?)',       # Samsung
                r'(Pixel\s*\d+[a-z]?)',       # Google Pixel
                r'(Mi|Redmi)\s*[\dA-Z]+',     # Xiaomi
                r'(HUAWEI|Nova)\s*[\dA-Z]+',  # Huawei
                r'(iPhone|iPad|SM-\w+|Pixel\s*\d+|Mi\s*\d+|Redmi\s*\w+|HUAWEI\s*\w+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, user_agent, re.IGNORECASE)
                if match:
                    return match.group(0)
            return 'Android'

        # Windows
        if 'windows' in ua:
            return 'Windows PC'

        # macOS
        if 'macintosh' in ua or 'mac os' in ua:
            return 'Mac'

        # Linux
        if 'linux' in ua:
            return 'Linux PC'

        return 'Не определено'


# ==================== STUDENT API ====================

@extend_schema(
    tags=['student'],
    summary='Мои курсы (ученик)',
    description='Список активных зачислений текущего ученика',
)
class StudentMyEnrollmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.student_profile:
            return Response({'detail': 'Нет профиля ученика'}, status=status.HTTP_403_FORBIDDEN)

        from groups.models import Enrollment
        enrollments = Enrollment.objects.filter(
            student=user.student_profile,
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        ).select_related('group', 'group__course', 'group__mentor', 'group__room')

        data = []
        for e in enrollments:
            data.append({
                'id': str(e.id),
                'group': {
                    'id': str(e.group.id),
                    'name': e.group.name,
                    'course_name': e.group.course.name,
                    'mentor_name': e.group.mentor.full_name,
                    'mentor_phone': e.group.mentor.phone,
                    'status': e.group.status,
                },
                'status': e.status,
                'enrolled_at': e.enrolled_at,
            })
        return Response(data)


@extend_schema(
    tags=['student'],
    summary='Мои посещения (ученик)',
    description='Посещения текущего ученика',
    parameters=[
        OpenApiParameter('page', OpenApiTypes.INT),
        OpenApiParameter('page_size', OpenApiTypes.INT),
    ],
)
class StudentMyAttendanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.student_profile:
            return Response({'detail': 'Нет профиля ученика'}, status=status.HTTP_403_FORBIDDEN)

        queryset = Attendance.objects.filter(
            student=user.student_profile
        ).select_related('group', 'group__course', 'lesson').order_by('-lesson_date')

        visit_date__gte = request.query_params.get('visit_date__gte')
        if visit_date__gte:
            queryset = queryset.filter(lesson_date__gte=visit_date__gte)
        visit_date__lte = request.query_params.get('visit_date__lte')
        if visit_date__lte:
            queryset = queryset.filter(lesson_date__lte=visit_date__lte)

        paginator = AttendancePagination()
        result_page = paginator.paginate_queryset(queryset, request)
        serializer = AttendanceListSerializer(result_page, many=True)
        return paginator.get_paginated_response(serializer.data)


@extend_schema(
    tags=['student'],
    summary='Мой процент посещаемости',
    description='Процент посещаемости текущего ученика',
)
class StudentMyAttendanceStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.student_profile:
            return Response({'detail': 'Нет профиля ученика'}, status=status.HTTP_403_FORBIDDEN)

        from groups.models import Enrollment
        enrollments = Enrollment.objects.filter(
            student=user.student_profile,
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        )

        stats = []
        for e in enrollments:
            attendances = Attendance.objects.filter(enrollment=e)
            total = attendances.count()
            present = attendances.filter(status__in=['present', 'late']).count()
            rate = round(present / total * 100, 1) if total > 0 else None
            stats.append({
                'group_id': str(e.group.id),
                'group_name': e.group.name,
                'total': total,
                'present': present,
                'absent': attendances.filter(status='absent').count(),
                'rate': rate,
            })

        total_all = sum(s['total'] for s in stats)
        present_all = sum(s['present'] for s in stats)
        overall_rate = round(present_all / total_all * 100, 1) if total_all > 0 else None

        return Response({
            'overall_rate': overall_rate,
            'by_group': stats,
        })


@extend_schema(
    tags=['student'],
    summary='Мои оплаты (ученик)',
    description='Счета и оплаты текущего ученика',
)
class StudentMyPaymentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.student_profile:
            return Response({'detail': 'Нет профиля ученика'}, status=status.HTTP_403_FORBIDDEN)

        from finance.models import Invoice
        invoices = Invoice.objects.filter(
            student=user.student_profile,
            is_cancelled=False
        ).select_related('enrollment', 'enrollment__group').order_by('-due_date')

        data = []
        for inv in invoices:
            data.append({
                'id': str(inv.id),
                'amount': inv.amount,
                'paid_amount': inv.paid_amount,
                'remaining': inv.remaining,
                'status': inv.status,
                'due_date': inv.due_date,
                'period_month': inv.period_month,
                'type': inv.type,
                'group_name': inv.enrollment.group.name if inv.enrollment else None,
            })
        return Response(data)


@extend_schema(
    tags=['student'],
    summary='Расписание на сегодня (ученик)',
    description='Занятия текущего ученика на сегодня',
)
class StudentMyScheduleTodayView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.student_profile:
            return Response({'detail': 'Нет профиля ученика'}, status=status.HTTP_403_FORBIDDEN)

        from groups.models import Enrollment
        from django.utils import timezone as tz

        today = tz.localdate()
        group_ids = Enrollment.objects.filter(
            student=user.student_profile,
            status=Enrollment.Status.ACTIVE
        ).values_list('group_id', flat=True)

        lessons = Lesson.objects.filter(
            group_id__in=group_ids,
            scheduled_at__date=today
        ).select_related('group', 'group__course', 'mentor').order_by('scheduled_at')

        data = []
        for l in lessons:
            data.append({
                'id': str(l.id),
                'group_name': l.group.name,
                'course_name': l.group.course.name,
                'mentor_name': l.mentor.full_name,
                'scheduled_at': l.scheduled_at,
                'duration_minutes': l.duration_minutes,
                'status': l.status,
            })
        return Response(data)
