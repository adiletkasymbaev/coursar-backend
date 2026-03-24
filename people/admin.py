from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Student, Mentor


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'phone', 'source', 'created_at']
    list_filter = ['source', 'created_at']
    search_fields = ['last_name', 'first_name', 'middle_name', 'phone']
    ordering = ['-created_at']
    readonly_fields = ['age', 'created_at', 'created_by']
    
    fieldsets = (
        (None, {
            'fields': ('last_name', 'first_name', 'middle_name', 'phone', 'parent_phone')
        }),
        (_('Дополнительная информация'), {
            'fields': ('birth_date', 'source', 'comment')
        }),
        (_('Служебная информация'), {
            'fields': ('created_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )
    
    def get_full_name(self, obj):
        return f"{obj.last_name} {obj.first_name}"
    get_full_name.short_description = 'ФИО'
    get_full_name.admin_order_field = 'last_name'
    
    def age(self, obj):
        return obj.age
    age.short_description = 'Возраст'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Mentor)
class MentorAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'phone', 'is_active']
    list_filter = ['is_active']
    search_fields = ['full_name', 'phone']
    ordering = ['full_name']
    
    fieldsets = (
        (None, {
            'fields': ('full_name', 'phone', 'specializations', 'is_active')
        }),
    )
