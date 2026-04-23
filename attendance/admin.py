from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Attendance, Lesson, MentorAttendance, MentorQRToken


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student_name', 'group_name', 'lesson_date', 'status']
    list_filter = ['status', 'lesson_date', 'group']
    search_fields = [
        'student__last_name', 'student__first_name',
        'group__name', 'enrollment__student__phone'
    ]
    ordering = ['-lesson_date', '-marked_at']
    readonly_fields = ['marked_at']
    
    fieldsets = (
        (None, {
            'fields': ('enrollment', 'student', 'group', 'lesson_date', 'status')
        }),
        (_('Заметка'), {
            'fields': ('note',)
        }),
        (_('Служебная информация'), {
            'fields': ('marked_by', 'marked_at'),
            'classes': ('collapse',)
        }),
    )
    
    def student_name(self, obj):
        if obj.enrollment:
            return f"{obj.enrollment.student.last_name} {obj.enrollment.student.first_name}"
        return f"{obj.student.last_name} {obj.student.first_name}"
    student_name.short_description = 'Студент'
    
    def group_name(self, obj):
        return str(obj.group)
    group_name.short_description = 'Группа'
    
    def enrollment_status(self, obj):
        if obj.enrollment:
            return obj.enrollment.status
        return 'Пробное'
    enrollment_status.short_description = 'Статус'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'student', 'group', 'enrollment', 'marked_by'
        )
    
    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.marked_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ['group_name', 'mentor_name', 'scheduled_at', 'status']
    list_filter = ['status', 'scheduled_at']
    search_fields = ['group__name', 'mentor__full_name']
    ordering = ['-scheduled_at']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('group', 'mentor', 'scheduled_at', 'duration_minutes', 'status')
        }),
        (_('Метаданные'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def group_name(self, obj):
        return str(obj.group)
    group_name.short_description = 'Группа'
    
    def mentor_name(self, obj):
        return obj.mentor.full_name
    mentor_name.short_description = 'Ментор'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('group', 'mentor')


@admin.register(MentorAttendance)
class MentorAttendanceAdmin(admin.ModelAdmin):
    list_display = ['mentor_name', 'visit_date', 'check_in', 'check_out', 'work_duration_minutes', 'is_cancelled', 'is_archived']
    list_filter = ['is_archived', 'visit_date', 'is_from_different_device']
    search_fields = ['mentor__full_name']
    ordering = ['-visit_date', '-check_in']
    readonly_fields = ['created_at', 'updated_at', 'work_duration_minutes', 'is_cancelled']
    
    fieldsets = (
        (None, {
            'fields': ('mentor', 'visit_date', 'check_in', 'check_out')
        }),
        (_('Устройство'), {
            'fields': ('device_fingerprint', 'device_model', 'is_from_different_device'),
            'classes': ('collapse',)
        }),
        (_('Отмена и архив'), {
            'fields': ('is_archived', 'cancelled_by', 'cancelled_at', 'cancellation_note'),
        }),
        (_('Метаданные'), {
            'fields': ('created_at', 'updated_at', 'work_duration_minutes', 'is_cancelled'),
            'classes': ('collapse',)
        }),
    )
    
    def mentor_name(self, obj):
        return obj.mentor.full_name
    mentor_name.short_description = 'Ментор'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('mentor', 'cancelled_by')


@admin.register(MentorQRToken)
class MentorQRTokenAdmin(admin.ModelAdmin):
    list_display = ['mentor_name', 'token', 'use_count', 'expires_at', 'is_valid']
    list_filter = ['expires_at']
    search_fields = ['mentor__full_name', 'token']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'is_expired', 'is_fully_used', 'is_valid']
    
    fieldsets = (
        (None, {
            'fields': ('mentor', 'token', 'use_count', 'used_at', 'expires_at')
        }),
        (_('Устройство'), {
            'fields': ('device_fingerprint',),
            'classes': ('collapse',)
        }),
        (_('Метаданные'), {
            'fields': ('created_at', 'is_expired', 'is_fully_used', 'is_valid'),
            'classes': ('collapse',)
        }),
    )
    
    def mentor_name(self, obj):
        return obj.mentor.full_name
    mentor_name.short_description = 'Ментор'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('mentor')
