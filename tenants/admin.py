from django.contrib import admin
from .models import Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ['name', 'domain_url', 'schema_name', 'created_at', 'updated_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description', 'domain_url']
    readonly_fields = ['created_at', 'updated_at', 'schema_name']
    fieldsets = (
        ('Tenant Information', {
            'fields': ('name', 'description', 'domain_url')
        }),
        ('Schema Information', {
            'fields': ('schema_name',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
