from django.test import TestCase
from tenants.models import Tenant
from integrations.models import WhatsAppAccount


class WhatsAppAccountTestCase(TestCase):
    def setUp(self):
        """Set up test data."""
        self.tenant = Tenant.objects.create(
            name='Test Tenant',
            schema_name='test_tenant'
        )

    def test_create_whatsapp_account(self):
        """Test creating a WhatsApp account."""
        account = WhatsAppAccount.objects.create(
            tenant=self.tenant,
            phone_number='+1234567890',
            session_id='test-session-123',
            status='CONNECTED',
        )
        
        self.assertEqual(account.phone_number, '+1234567890')
        self.assertEqual(account.status, 'CONNECTED')
        self.assertEqual(account.tenant, self.tenant)

    def test_unique_phone_number(self):
        """Test that phone numbers are unique."""
        WhatsAppAccount.objects.create(
            tenant=self.tenant,
            phone_number='+1234567890',
            session_id='test-session-1',
        )
        
        with self.assertRaises(Exception):
            WhatsAppAccount.objects.create(
                tenant=self.tenant,
                phone_number='+1234567890',
                session_id='test-session-2',
            )

    def test_unique_session_id(self):
        """Test that session IDs are unique."""
        WhatsAppAccount.objects.create(
            tenant=self.tenant,
            phone_number='+1234567890',
            session_id='test-session-123',
        )
        
        with self.assertRaises(Exception):
            WhatsAppAccount.objects.create(
                tenant=self.tenant,
                phone_number='+9876543210',
                session_id='test-session-123',
            )

    def test_whatsapp_account_str(self):
        """Test the string representation of WhatsAppAccount."""
        account = WhatsAppAccount.objects.create(
            tenant=self.tenant,
            phone_number='+1234567890',
            session_id='test-session-123',
        )
        
        self.assertEqual(str(account), f'+1234567890 ({self.tenant.name})')

    def test_account_cascade_delete(self):
        """Test that accounts are deleted when tenant is deleted."""
        account = WhatsAppAccount.objects.create(
            tenant=self.tenant,
            phone_number='+1234567890',
            session_id='test-session-123',
        )
        
        account_id = account.id
        self.tenant.delete()
        
        with self.assertRaises(WhatsAppAccount.DoesNotExist):
            WhatsAppAccount.objects.get(id=account_id)
