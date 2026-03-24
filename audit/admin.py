from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import ActionLog


@admin.register(ActionLog)
class ActionLogAdmin(admin.ModelAdmin):
    list_display = [
        'created_at', 'user', 'action', 'entity_type',
        'entity_id_short', 'payload_summary'
    ]
    list_filter = ['action', 'entity_type', 'created_at', 'user']
    search_fields = ['entity_id', 'user__username', 'action']
    ordering = ['-created_at']
    readonly_fields = ['id', 'user', 'action', 'entity_type', 'entity_id', 'payload', 'created_at']
    
    fieldsets = (
        (None, {
            'fields': ('id', 'user', 'action', 'entity_type', 'entity_id', 'payload', 'created_at')
        }),
    )
    
    def entity_id_short(self, obj):
        return str(obj.entity_id)[:8]
    entity_id_short.short_description = 'Entity ID'
    
    def payload_summary(self, obj):
        if not obj.payload:
            return '-'
        keys = list(obj.payload.keys())
        if len(keys) > 3:
            return ', '.join(keys[:3]) + '...'
        return ', '.join(keys)
    payload_summary.short_description = 'Данные'
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
