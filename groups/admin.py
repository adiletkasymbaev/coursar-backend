from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django import forms
from .models import Group, Enrollment


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    fields = ['student', 'status', 'enrolled_at', 'custom_price']
    readonly_fields = ['student', 'status', 'enrolled_at', 'custom_price']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ['name', 'course', 'mentor', 'status', 'started_at']
    list_filter = ['status', 'course', 'mentor', 'started_at']
    search_fields = ['name', 'course__name', 'mentor__full_name']
    ordering = ['-started_at']
    readonly_fields = ['students_count']
    
    fieldsets = (
        (None, {
            'fields': (
                'name', 'course', 'mentor', 'room',
                'default_price', 'max_students', 'status'
            )
        }),
        (_('Расписание'), {
            'fields': ('schedule', 'started_at', 'prep_lesson_at', 'ended_at')
        }),
        (_('Информация'), {
            'fields': ('students_count', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def students_count(self, obj):
        return obj.active_students_count
    students_count.short_description = 'Студентов'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('course', 'mentor', 'room')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['student_name', 'group_name', 'status', 'enrolled_at']
    list_filter = ['status', 'contract_status', 'enrolled_at']
    search_fields = [
        'student__last_name', 'student__first_name',
        'group__name', 'student__phone'
    ]
    ordering = ['-enrolled_at']
    readonly_fields = ['enrolled_at', 'created_by', 'transferred_to']
    
    fieldsets = (
        (None, {
            'fields': ('student', 'group', 'status', 'contract_status')
        }),
        (_('Финансы'), {
            'fields': ('custom_price', 'first_month_price'),
            'classes': ('collapse',)
        }),
        (_('Даты'), {
            'fields': ('enrolled_at', 'exited_at', 'freeze_until')
        }),
        (_('Отчисление/Перевод'), {
            'fields': ('exit_reason', 'exit_comment', 'transferred_to'),
            'classes': ('collapse',)
        }),
        (_('Служебная информация'), {
            'fields': ('created_by',),
            'classes': ('collapse',)
        }),
    )
    
    def student_name(self, obj):
        return f"{obj.student.last_name} {obj.student.first_name}"
    student_name.short_description = 'Студент'
    student_name.admin_order_field = 'student__last_name'
    
    def group_name(self, obj):
        return str(obj.group)
    group_name.short_description = 'Группа'
    group_name.admin_order_field = 'group__name'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'student', 'group', 'group__course', 'created_by'
        )
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
