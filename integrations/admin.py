from django.contrib import admin
from integrations.models import WhatsAppAccount


@admin.register(WhatsAppAccount)
class WhatsAppAccountAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'tenant', 'status', 'session_id', 'last_connected', 'created_at']
    list_filter = ['status', 'created_at', 'tenant']
    search_fields = ['phone_number', 'session_id', 'tenant__name']
    readonly_fields = ['session_id', 'created_at', 'updated_at']
    fieldsets = (
        ('Connection Info', {
            'fields': ('tenant', 'phone_number', 'session_id', 'status')
        }),
        ('QR Code', {
            'fields': ('qr_code_data',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'last_connected'),
            'classes': ('collapse',)
        }),
    )
