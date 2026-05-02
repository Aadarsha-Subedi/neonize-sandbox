# Integrations App - WhatsApp Accounts

## Overview

The `integrations` app manages external integrations in your multi-tenant SaaS. Currently, it focuses on WhatsApp account connections through Neonize.

This app lives in the **public schema** (shared across all tenants), allowing the Orchestrator to query all active WhatsApp connections globally in a single query.

## WhatsAppAccount Model

### Purpose
Tracks WhatsApp connections across all tenants. Each account represents a single WhatsApp session tied to a phone number.

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `tenant` | ForeignKey | Link to the Tenant this account belongs to |
| `phone_number` | CharField | The WhatsApp phone number (e.g., +1234567890) - **Unique** |
| `session_id` | CharField | Neonize session identifier used for Redis/Postgres key lookups - **Unique** |
| `status` | CharField | Connection state: `DISCONNECTED`, `CONNECTING`, or `CONNECTED` |
| `qr_code_data` | TextField | QR code string for authentication (cleared after connection) |
| `created_at` | DateTimeField | When the account was created |
| `last_connected` | DateTimeField | Last successful connection timestamp |
| `updated_at` | DateTimeField | Last update timestamp |

### Indexes
- `(tenant, status)` - Fast queries like "get all connected accounts for this tenant"
- `(session_id)` - Fast lookup by session ID for the Orchestrator

### Meta Options
- **Ordering**: `-created_at` (newest first)
- **Admin**: Fully registered with search, filtering, and fieldsets

## API Endpoints

All endpoints are prefixed with `/api/integrations/whatsapp-accounts/`

### List & CRUD
- `GET /api/integrations/whatsapp-accounts/` - List all accounts (paginated)
- `POST /api/integrations/whatsapp-accounts/` - Create new account
- `GET /api/integrations/whatsapp-accounts/{id}/` - Retrieve single account
- `PATCH /api/integrations/whatsapp-accounts/{id}/` - Update account
- `DELETE /api/integrations/whatsapp-accounts/{id}/` - Delete account

### Custom Actions
- `GET /api/integrations/whatsapp-accounts/active/` - Get all CONNECTED accounts
- `GET /api/integrations/whatsapp-accounts/by_tenant/?tenant_id=1` - Get accounts for specific tenant
- `PATCH /api/integrations/whatsapp-accounts/{id}/update_status/` - Change account status
- `PATCH /api/integrations/whatsapp-accounts/{id}/update_qr_code/` - Update QR code data

## Usage Examples

### Creating a WhatsApp Account
```python
from integrations.models import WhatsAppAccount
from tenants.models import Tenant

tenant = Tenant.objects.get(id=1)
account = WhatsAppAccount.objects.create(
    tenant=tenant,
    phone_number='+1234567890',
    session_id='unique-neonize-session-id',
    status='CONNECTING',
    qr_code_data='...',  # QR code string
)
```

### Finding All Active Accounts
```python
active_accounts = WhatsAppAccount.objects.filter(status='CONNECTED')
```

### Finding Accounts by Tenant
```python
tenant = Tenant.objects.get(id=1)
accounts = tenant.whatsapp_accounts.all()  # Using reverse relation
```

### Querying by Session ID
```python
# Used by the Orchestrator to find account state
account = WhatsAppAccount.objects.get(session_id='unique-id')
```

## Admin Interface

Access WhatsApp accounts via Django admin at `/admin/integrations/whatsappaccount/`

Features:
- Search by phone number, session ID, or tenant name
- Filter by status, creation date, or tenant
- Inline status updates
- Collapsible sections for QR code and timestamps

## Testing

Run tests with:
```bash
python manage.py test integrations.tests.WhatsAppAccountTestCase
```

Tests cover:
- Model creation and field validation
- Uniqueness constraints (phone_number, session_id)
- Cascade delete behavior
- String representation

## Multi-Tenancy Notes

- **Public Schema**: WhatsAppAccount lives here (shared across all tenants)
- **Tenant Isolation**: Each account is linked to exactly one Tenant
- **Orchestrator Access**: Can query all accounts globally without schema switching
- **Data Integrity**: Cascade delete ensures cleanup if a Tenant is deleted

## Future Extensions

- Add support for other messaging platforms (Telegram, SMS, etc.)
- Implement connection retry logic
- Add webhook authentication keys
- Support for business account features
