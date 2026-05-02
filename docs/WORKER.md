# WhatsApp Connection Worker

## Overview

The `whatsapp_worker.py` is the **bridge between Django and WhatsApp**. It:

1. Reads WhatsApp accounts from the public database (`integrations.WhatsAppAccount`)
2. Initializes async connections using the Neonize library
3. Listens for events (QR codes, connection, disconnection)
4. Persists account status and QR codes back to the database
5. Allows the Django API to expose QR codes to your frontend

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Django Backend                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  API Endpoints (/api/integrations/whatsapp-accounts/)    │   │
│  └────────────────────────┬─────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────────┐
        │   Public Database Table                   │
        │   (WhatsAppAccount)                       │
        │  - phone_number                           │
        │  - session_id                             │
        │  - status (DISCONNECTED/CONNECTING/...)   │
        │  - qr_code_data (for QR display)          │
        └───────────────────────────────────────────┘
                            ▲
                            │
        ┌───────────────────┴───────────────────┐
        │                                       │
        ▼                                       ▼
┌──────────────────┐              ┌──────────────────┐
│ whatsapp_worker  │              │ Frontend (React/ │
│                  │              │ Vue/etc)         │
│ - Reads accounts │              │                  │
│ - Connects to WA │              │ - Polls for QR   │
│ - Saves QR/      │◄─────────────│ - Shows QR code  │
│   status to DB   │              │ - User scans     │
│ - Async event    │              │   and confirms   │
│   listeners      │              └──────────────────┘
└──────────────────┘
        │
        ▼
    ┌─────────────────┐
    │ WhatsApp via    │
    │ Neonize (Go)    │
    └─────────────────┘
```

## Components

### WhatsAppWorker Class

The main orchestrator that:

1. **`start_whatsapp_session(account)`** - Initializes a single WhatsApp connection
2. **`start_all_sessions()`** - Loads all accounts and starts them concurrently
3. **`reload_accounts()`** - Periodically checks for new accounts (hot-add)
4. **`run()`** - Main event loop that keeps the worker running

### Event Handlers

Each connection listens for Neonize events:

- **`QRDataEv`** - Triggered when WhatsApp generates a new QR code
  - Saves QR string to `account.qr_code_data`
  - Sets status to `'CONNECTING'`
  - Frontend polls this field to display QR

- **`ConnectedEv`** - Triggered on successful WhatsApp connection
  - Sets status to `'CONNECTED'`
  - Clears `qr_code_data` (no longer needed)
  - Records `last_connected` timestamp

- **`DisconnectedEv`** - Triggered when connection is lost
  - Sets status to `'DISCONNECTED'`
  - Clears `qr_code_data`
  - Logs the disconnection reason

## Running Locally

### Prerequisites

1. PostgreSQL running (with correct credentials in `.env`)
2. Redis running
3. Python 3.12+ with virtual environment
4. Neonize library installed

### Setup

```bash
# Install dependencies
cd backend
pip install -e .

# Ensure .env has DATABASE_URL
cat ../.env | grep DATABASE_URL

# Run Django migrations
python manage.py migrate_schemas --shared
```

### Run the Worker

```bash
cd ../
python whatsapp_worker.py
```

**Output:**
```
2026-05-01 10:30:45,123 - __main__ - INFO - ======================================================================
2026-05-01 10:30:45,123 - __main__ - INFO - WhatsApp Connection Worker - Neonize Integration
2026-05-01 10:30:45,123 - __main__ - INFO - Django Settings: config.settings
2026-05-01 10:30:45,123 - __main__ - INFO - Database: Using DATABASE_URL from environment
2026-05-01 10:30:45,123 - __main__ - INFO - ======================================================================
2026-05-01 10:30:46,234 - __main__ - INFO - WhatsApp Worker starting...
2026-05-01 10:30:46,567 - __main__ - INFO - Found 2 WhatsApp account(s) to manage
2026-05-01 10:30:47,890 - __main__ - INFO - Starting WhatsApp session for +1234567890 (Tenant: acme, Session: tenant_1_session)
2026-05-01 10:30:50,123 - __main__ - INFO - New QR code generated for +1234567890
2026-05-01 10:30:50,234 - __main__ - INFO - QR code saved to database for +1234567890 (Tenant: acme)
```

### Test with Django Shell

```bash
cd backend
python manage.py shell

# Inside shell:
from integrations.models import WhatsAppAccount
from django.conf import settings

# Check if worker has saved QR codes
accounts = WhatsAppAccount.objects.all()
for account in accounts:
    print(f"{account.phone_number}: {account.status} - QR: {bool(account.qr_code_data)}")
```

## Running in Docker

### Build

```bash
cd backend
docker-compose build
```

### Run All Services

```bash
# Start postgres, redis, web server, and worker
docker-compose up -d

# View worker logs
docker-compose logs -f whatsapp_worker

# Gracefully stop
docker-compose down
```

### Individual Commands

```bash
# Just the worker
docker-compose up whatsapp_worker

# Just the web server
docker-compose up web

# Run migrations in container
docker-compose run --rm web python manage.py migrate_schemas --shared
```

## Integration with Frontend

### API Endpoint: Get QR Code

```bash
# Get all accounts with pending QR codes (CONNECTING status)
curl http://localhost:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Response:
{
  "count": 1,
  "results": [
    {
      "id": 1,
      "phone_number": "+1234567890",
      "session_id": "tenant_1_session",
      "status": "CONNECTING",
      "qr_code_data": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA...",
      "created_at": "2026-05-01T10:30:47Z",
      "last_connected": null,
      "tenant": 1,
      "tenant_name": "acme"
    }
  ]
}
```

### Frontend QR Display Pattern

```javascript
// React example
useEffect(() => {
  const interval = setInterval(async () => {
    const response = await fetch('/api/integrations/whatsapp-accounts/');
    const data = await response.json();
    
    const pendingAccounts = data.results.filter(acc => acc.status === 'CONNECTING');
    
    if (pendingAccounts.length > 0) {
      const qrCode = pendingAccounts[0];
      setQrImage(qrCode.qr_code_data);
      setPhoneNumber(qrCode.phone_number);
    } else {
      setQrImage(null);
    }
  }, 2000); // Poll every 2 seconds
  
  return () => clearInterval(interval);
}, []);
```

## Troubleshooting

### Worker won't start

**Error:** `ModuleNotFoundError: No module named 'neonize'`

```bash
# Solution: Install Neonize
pip install neonize
```

**Error:** `DATABASE_URL environment variable is not set`

```bash
# Solution: Ensure .env exists with DATABASE_URL
cat backend/.env | grep DATABASE_URL
# Should output: DATABASE_URL=postgresql://...
```

### QR code not appearing

1. Check worker is running:
   ```bash
   docker-compose ps whatsapp_worker
   ```

2. Check worker logs for errors:
   ```bash
   docker-compose logs -f whatsapp_worker
   ```

3. Check database has accounts:
   ```bash
   python backend/manage.py shell
   from integrations.models import WhatsAppAccount
   print(WhatsAppAccount.objects.count())
   ```

4. Manually trigger QR scan:
   - Stop worker: `docker-compose stop whatsapp_worker`
   - Restart: `docker-compose up whatsapp_worker`

### Connection drops repeatedly

**Possible causes:**
- Network connectivity issues
- WhatsApp account banned (scan again)
- Database connectivity issues

**Check logs:**
```bash
docker-compose logs whatsapp_worker | grep -i "disconnect\|error"
```

### Hot-adding new accounts

The worker checks for new accounts every 30 seconds. Simply add a new `WhatsAppAccount` record via the API:

```bash
curl -X POST http://localhost:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant": 1,
    "phone_number": "+9876543210",
    "session_id": "unique-session-id",
    "status": "DISCONNECTED"
  }'
```

Worker will automatically detect and connect within 30 seconds.

## Advanced Usage

### Environment Variables

```bash
# Optional logging level (DEBUG, INFO, WARNING, ERROR)
WORKER_LOG_LEVEL=INFO

# Optional reload check interval (seconds)
WORKER_RELOAD_INTERVAL=30

# Optional connection timeout (seconds)
NEONIZE_CONNECT_TIMEOUT=60
```

### Custom Event Handlers

Extend the worker to add custom logic:

```python
@client.event(MessageEv)
async def on_message(client, message):
    # Handle incoming messages
    print(f"Message from {message.chat}: {message.text}")
    
    # You could save to a Message model in a tenant-specific schema
    # Note: MessageEv requires tenant-specific app
```

### Monitoring

```python
# Add to worker to export metrics to Prometheus, DataDog, etc.
from prometheus_client import Counter, Gauge

connections_total = Counter('whatsapp_connections_total', 'Total connections')
active_connections = Gauge('whatsapp_connections_active', 'Active connections')

# In event handlers:
connections_total.inc()
active_connections.set(len(worker.active_clients))
```

## Performance Considerations

- **Connection scaling:** Each connection is async, so 1000+ accounts can run on single worker
- **Database queries:** Consider indexing `(status, tenant_id)` for faster queries
- **Memory:** Each active connection uses ~50-100MB RAM
- **CPU:** Go engine handles heavy lifting, minimal Python CPU usage

## Multi-Worker Deployment

For production with many accounts:

```yaml
whatsapp_worker_1:
  # Run workers 1-10 to handle 1000+ accounts
whatsapp_worker_2:
  # Use environment variable to segment accounts
  environment:
    WORKER_SHARD_ID: 2
    WORKER_TOTAL_SHARDS: 10
```

Then in worker code:

```python
shard_id = int(os.getenv('WORKER_SHARD_ID', 1))
total_shards = int(os.getenv('WORKER_TOTAL_SHARDS', 1))

# Shard accounts by ID
accounts = WhatsAppAccount.objects.filter(
    id__mod=total_shards,
    id__modulus=shard_id
)
```

## Testing

```bash
# Run tests
pytest tests/test_worker.py -v

# Test with mock accounts
python manage.py shell < tests/fixtures/create_test_accounts.py

# Run worker with single account
python whatsapp_worker.py --account-id 1
```

## Next Steps

1. **Message handling** - Process incoming WhatsApp messages
2. **Webhook integration** - Send events to external APIs
3. **Failover & retry** - Automatic reconnection with backoff
4. **Metrics & monitoring** - Prometheus, CloudWatch, DataDog
5. **Multi-worker orchestration** - Redis-based task distribution
