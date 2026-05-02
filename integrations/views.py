from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from integrations.models import WhatsAppAccount
from integrations.serializers import WhatsAppAccountSerializer


class WhatsAppAccountViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing WhatsApp account connections.
    
    Provides CRUD operations and custom actions for WhatsApp accounts.
    All operations are scoped to the current tenant (determined by request domain).
    """
    serializer_class = WhatsAppAccountSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['phone_number', 'session_id']
    ordering_fields = ['created_at', 'phone_number', 'status']
    ordering = ['-created_at']
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Filter WhatsApp accounts by current tenant.
        
        The current tenant is determined by the request domain via middleware.
        This ensures each tenant only sees their own WhatsApp connections.
        """
        tenant = getattr(self.request, 'tenant', None)
        if not tenant:
            # No tenant context - this shouldn't happen if middleware is working
            return WhatsAppAccount.objects.none()
        
        # Return only accounts for this tenant
        return WhatsAppAccount.objects.filter(tenant=tenant)

    def perform_create(self, serializer):
        """
        Create a new WhatsApp account for the current tenant.
        
        Automatically associates the account with the current tenant.
        """
        tenant = getattr(self.request, 'tenant', None)
        if not tenant:
            return Response(
                {'error': 'Unable to identify tenant'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer.save(tenant=tenant)

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active (connected) WhatsApp accounts for this tenant."""
        accounts = self.get_queryset().filter(status='CONNECTED')
        serializer = self.get_serializer(accounts, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update the status of a WhatsApp account."""
        account = self.get_object()
        new_status = request.data.get('status')
        
        if new_status not in dict(WhatsAppAccount.STATUS_CHOICES):
            return Response(
                {
                    'error': f'Invalid status. Choose from: {list(dict(WhatsAppAccount.STATUS_CHOICES).keys())}'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        account.status = new_status
        account.save()
        
        serializer = self.get_serializer(account)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def update_qr_code(self, request, pk=None):
        """Update the QR code data for a WhatsApp account."""
        account = self.get_object()
        qr_code_data = request.data.get('qr_code_data')
        
        if not qr_code_data:
            return Response(
                {'error': 'qr_code_data is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        account.qr_code_data = qr_code_data
        account.save()
        
        serializer = self.get_serializer(account)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_status(self, request):
        """
        Get WhatsApp accounts by status for this tenant.
        
        Query parameter: status (DISCONNECTED, CONNECTING, CONNECTED)
        """
        status_filter = request.query_params.get('status')
        if not status_filter:
            return Response(
                {'error': 'status query parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if status_filter not in dict(WhatsAppAccount.STATUS_CHOICES):
            return Response(
                {'error': f'Invalid status: {status_filter}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        accounts = self.get_queryset().filter(status=status_filter)
        serializer = self.get_serializer(accounts, many=True)
        return Response(serializer.data)
