from rest_framework import serializers
from integrations.models import WhatsAppAccount


class WhatsAppAccountSerializer(serializers.ModelSerializer):
    """
    Serializer for WhatsApp account connections.
    
    The tenant field is automatically set by the view based on the current tenant.
    """
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    
    class Meta:
        model = WhatsAppAccount
        fields = [
            'id',
            'tenant',
            'tenant_name',
            'phone_number',
            'session_id',
            'status',
            'qr_code_data',
            'created_at',
            'last_connected',
            'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at', 'tenant_name']
