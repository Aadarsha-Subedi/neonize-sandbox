# WhatsApp Worker - Quick Start Guide

## 5-Minute Setup

### 1. Verify Prerequisites
```bash
cd backend
source .venv/bin/activate
python manage.py check
# Should output: System check identified no issues
```

### 2. Create a Test Account
```bash
python manage.py shell
```

```python
from integrations.models import WhatsAppAccount
from tenants.models import Tenant

# Get or create tenant
tenant = Tenant.objects.first()

# Create WhatsApp account
account = WhatsAppAccount.objects.create(
    tenant=tenant,
    phone_number='+1234567890',
    session_id='test_session_001',
    status='DISCONNECTED'
)

print(f"Created: {account}")
# Output: +1234567890 (My Tenant)

exit()
```

### 3. Run Worker (Locally)
```bash
cd ../
python whatsapp_worker.py
```

**Expected output:**
```
2026-05-01 10:30:45 - __main__ - INFO - WhatsApp Worker starting...
2026-05-01 10:30:46 - __main__ - INFO - Found 1 WhatsApp account(s) to manage
2026-05-01 10:30:47 - __main__ - INFO - Starting WhatsApp session...
2026-05-01 10:30:50 - __main__ - INFO - New QR code generated for +1234567890
```

### 4. Check QR Code in Database
```bash
# In another terminal
cd backend
python manage.py shell
```

```python
from integrations.models import WhatsAppAccount

account = WhatsAppAccount.objects.get(phone_number='+1234567890')
print(f"Status: {account.status}")
print(f"QR Code: {account.qr_code_data[:50]}...")  # First 50 chars
```

### 5. Check via API
```bash
curl http://localhost:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer YOUR_TOKEN" | jq '.results[0].qr_code_data'
```

## Docker Setup

### Run All Services
```bash
cd backend
docker-compose up -d

# View logs
docker-compose logs -f whatsapp_worker
```

### Troubleshoot
```bash
# Check if containers are running
docker-compose ps

# View full logs with timestamps
docker-compose logs --timestamps whatsapp_worker

# Run migrations (if needed)
docker-compose run --rm web python manage.py migrate_schemas --shared

# Stop and remove
docker-compose down
```

## What's Happening Behind the Scenes

```
┌─────────────────────────────────────────────────────────────┐
│ whatsapp_worker.py starts                                   │
└────────────────────┬────────────────────────────────────────┘
                     ▼
         ┌─────────────────────────┐
         │ Reads WhatsAppAccount   │
         │ from public database    │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ Initializes Neonize     │
         │ client with DATABASE_URL│
         │ and session_id          │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ WhatsApp sends QR code  │
         │ (QRDataEv event)        │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ Worker saves QR to:     │
         │ qr_code_data field      │
         │ status = CONNECTING     │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ Frontend polls API      │
         │ and shows QR image      │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ User scans QR with      │
         │ WhatsApp mobile         │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ WhatsApp confirms       │
         │ (ConnectedEv event)     │
         └────────────┬────────────┘
                      ▼
         ┌─────────────────────────┐
         │ Worker updates:         │
         │ status = CONNECTED      │
         │ qr_code_data = NULL     │
         │ last_connected = now()  │
         └─────────────────────────┘
```

## Common Tasks

### View Worker Logs
```bash
docker-compose logs -f whatsapp_worker --tail 100
```

### Add New Account (Hot-Add)
```bash
# Worker checks for new accounts every 30 seconds
curl -X POST http://localhost:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant": 1,
    "phone_number": "+9876543210",
    "session_id": "new_session_002",
    "status": "DISCONNECTED"
  }'

# Wait ~30 seconds, worker will auto-detect and connect
```

### Remove Account
```bash
curl -X DELETE http://localhost:8000/api/integrations/whatsapp-accounts/1/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Worker will clean up connection automatically
```

### Manual Status Update
```bash
curl -X PATCH http://localhost:8000/api/integrations/whatsapp-accounts/1/update_status/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "DISCONNECTED"}'
```

## Debugging Tips

### Enable Verbose Logging
Edit `whatsapp_worker.py` line ~14:
```python
logging.basicConfig(level=logging.DEBUG)  # Change from INFO
```

### Test Database Connection
```bash
python backend/manage.py shell
from config.utils import get_database_url
print(get_database_url())
```

### Test Neonize Import
```bash
python -c "from neonize.aioze.client import NewAClient; print('✓ Neonize installed')"
```

### Manual Database Check
```bash
cd backend
python manage.py shell
from integrations.models import WhatsAppAccount
for acc in WhatsAppAccount.objects.all():
    print(f"{acc.phone_number}: {acc.status} - QR: {bool(acc.qr_code_data)}")
```

## Next Steps

1. **Integrate frontend** - Show QR in React/Vue component
2. **Message handling** - Listen to incoming WhatsApp messages
3. **Webhook notifications** - Alert frontend when status changes
4. **Error recovery** - Auto-reconnect with backoff
5. **Production deployment** - Run multiple workers for scaling

See [WORKER.md](./WORKER.md) for comprehensive documentation.
