from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Course, Room


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'default_price', 'duration_months', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['name']
    ordering = ['name']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'category', 'default_price', 'duration_months', 'is_active')
        }),
    )


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'capacity', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name']
    ordering = ['name']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'capacity', 'is_active')
        }),
    )
