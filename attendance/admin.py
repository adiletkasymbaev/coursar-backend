from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Attendance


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
