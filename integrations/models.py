from django.db import models
from tenants.models import Tenant


class WhatsAppAccount(models.Model):
    """
    WhatsApp account connection model for multi-tenancy.
    
    This model lives in the public schema and tracks all WhatsApp connections
    across all tenants. The Orchestrator queries this to find active sessions.
    """
    STATUS_CHOICES = [
        ('DISCONNECTED', 'Disconnected'),
        ('CONNECTING', 'Connecting'),
        ('CONNECTED', 'Connected'),
    ]

    # Link this connection to a specific tenant
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='whatsapp_accounts')

    # Phone number this account is connected to
    phone_number = models.CharField(max_length=20, unique=True)

    # Session ID - used by Neonize to find keys in Redis/Postgres
    session_id = models.CharField(max_length=100, unique=True)

    # Connection status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='DISCONNECTED'
    )

    # QR code data for authentication
    qr_code_data = models.TextField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    last_connected = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'WhatsApp Account'
        verbose_name_plural = 'WhatsApp Accounts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['session_id']),
        ]

    def __str__(self):
        return f"{self.phone_number} ({self.tenant.name})"
