# Tenant-Scoped Authentication Quickstart

## 5-Minute Setup Guide

### Prerequisites
- Django server running on `localhost:8000`
- PostgreSQL database configured
- Python dependencies installed

### Step 1: Create a New Tenant Account

```bash
curl -X POST http://localhost:8000/api/auth/tenant-signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corp",
    "email": "admin@acmecorp.com",
    "password": "SecurePass123!",
    "password2": "SecurePass123!",
    "domain_url": "acmecorp.example.com",
    "schema_name": "acmecorp",
    "description": "Acme Corporation tenant"
  }'
```

**Response** (201 Created):
```json
{
  "id": 1,
  "name": "Acme Corp",
  "email": "admin@acmecorp.com",
  "domain_url": "acmecorp.example.com",
  "schema_name": "acmecorp",
  "created_at": "2024-05-02T10:30:00Z",
  "message": "Tenant created successfully. Access your account at https://acmecorp.example.com"
}
```

### Step 2: Update `/etc/hosts` for Local Testing

```bash
# Add to /etc/hosts (Linux/Mac)
127.0.0.1 acmecorp.example.com

# Or on Windows, edit: C:\Windows\System32\drivers\etc\hosts
```

### Step 3: Login to Tenant Account

Access from the tenant's domain:

```bash
curl -X POST http://acmecorp.example.com:8000/api/auth/tenant-login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@acmecorp.com",
    "password": "SecurePass123!"
  }'
```

**Response** (200 OK):
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "tenant": {
    "id": 1,
    "name": "Acme Corp",
    "email": "admin@acmecorp.com",
    "domain_url": "acmecorp.example.com",
    "schema_name": "acmecorp"
  }
}
```

### Step 4: Use Access Token to Access Tenant APIs

```bash
ACCESS_TOKEN="eyJ0eXAiOiJKV1QiLCJhbGc..."

# List WhatsApp accounts for this tenant
curl -X GET http://acmecorp.example.com:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"

# Create WhatsApp connection
curl -X POST http://acmecorp.example.com:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "+1234567890"
  }'
```

### Step 5: Refresh Access Token (if expired)

```bash
REFRESH_TOKEN="eyJ0eXAiOiJKV1QiLCJhbGc..."

curl -X POST http://acmecorp.example.com:8000/api/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{
    "refresh": "'$REFRESH_TOKEN'"
  }'
```

## Multi-Tenant Example

Create multiple tenants:

```bash
# Tenant 1
curl -X POST http://localhost:8000/api/auth/tenant-signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corp",
    "email": "admin@acme.com",
    "password": "SecurePass123!",
    "password2": "SecurePass123!",
    "domain_url": "acme.example.com",
    "schema_name": "acme"
  }'

# Tenant 2
curl -X POST http://localhost:8000/api/auth/tenant-signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "TechCorp",
    "email": "admin@techcorp.com",
    "password": "SecurePass123!",
    "password2": "SecurePass123!",
    "domain_url": "techcorp.example.com",
    "schema_name": "techcorp"
  }'
```

Update `/etc/hosts`:
```
127.0.0.1 acme.example.com
127.0.0.1 techcorp.example.com
```

Login to different tenants:

```bash
# Login to Acme tenant
curl -X POST http://acme.example.com:8000/api/auth/tenant-login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@acme.com",
    "password": "SecurePass123!"
  }'

# Login to TechCorp tenant (different token!)
curl -X POST http://techcorp.example.com:8000/api/auth/tenant-login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@techcorp.com",
    "password": "SecurePass123!"
  }'
```

## Frontend Integration (React Example)

```typescript
// types.ts
interface LoginResponse {
  access: string;
  refresh: string;
  tenant: {
    id: number;
    name: string;
    email: string;
    domain_url: string;
    schema_name: string;
  };
}

// api.ts
const TENANT_DOMAIN = window.location.hostname; // e.g., acmecorp.example.com

export async function tenantSignup(data: {
  name: string;
  email: string;
  password: string;
  password2: string;
  domain_url: string;
  schema_name: string;
}) {
  const response = await fetch('http://localhost:8000/api/auth/tenant-signup/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  return response.json();
}

export async function tenantLogin(email: string, password: string) {
  // Always use tenant domain for login
  const response = await fetch(`http://${TENANT_DOMAIN}:8000/api/auth/tenant-login/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return response.json() as Promise<LoginResponse>;
}

export async function getWhatsAppAccounts(accessToken: string) {
  const response = await fetch(`http://${TENANT_DOMAIN}:8000/api/integrations/whatsapp-accounts/`, {
    headers: {
      'Authorization': `Bearer ${accessToken}`,
    },
  });
  return response.json();
}

// auth-context.tsx
import { createContext, useState } from 'react';

interface AuthContextType {
  accessToken: string | null;
  tenant: any | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }) {
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [tenant, setTenant] = useState<any | null>(null);

  async function login(email: string, password: string) {
    const response = await tenantLogin(email, password);
    setAccessToken(response.access);
    setTenant(response.tenant);
    localStorage.setItem('access_token', response.access);
    localStorage.setItem('refresh_token', response.refresh);
  }

  function logout() {
    setAccessToken(null);
    setTenant(null);
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  }

  return (
    <AuthContext.Provider value={{ accessToken, tenant, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
```

## Error Responses

### Invalid Credentials (401 Unauthorized)
```json
{
  "non_field_errors": ["Invalid email or password."]
}
```

### Duplicate Email (400 Bad Request)
```json
{
  "email": ["An account with this email already exists."]
}
```

### Tenant Not Found (400 Bad Request)
```json
{
  "non_field_errors": ["Unable to identify tenant. Please access via your tenant domain."]
}
```

### Password Mismatch (400 Bad Request)
```json
{
  "password": ["Passwords must match."]
}
```

## Database Inspection

### View all tenants (public schema)
```bash
psql -d neonize -c "SELECT id, name, email, domain_url, schema_name FROM tenants_tenant;"
```

### View tenant-specific data (switch schema)
```bash
psql -d neonize
SET search_path TO acmecorp;
SELECT * FROM integrations_whatsappaccount;
```

## Running Django Management Commands

### Create migration
```bash
python manage.py makemigrations tenants
python manage.py migrate
```

### Apply migrations to all tenant schemas
```bash
python manage.py migrate_schemas
```

### Shell with tenant context
```bash
python manage.py shell_plus
>>> from tenants.models import Tenant
>>> t = Tenant.objects.first()
>>> t.check_password('SecurePass123!')
True
```

## Common Issues & Solutions

### Issue: "Unable to identify tenant"
**Cause**: Not accessing from correct tenant domain
**Solution**: Update `/etc/hosts` and use correct domain in requests

### Issue: "Invalid email or password"
**Cause**: Mismatch between request domain and tenant record
**Solution**: Verify domain_url in Tenant record matches request domain

### Issue: WhatsApp accounts showing but not per-tenant
**Cause**: WhatsAppAccount not linked to tenant
**Solution**: Verify WhatsAppAccount.tenant_id is set correctly

### Issue: Migrations not working
**Cause**: Pending migrations in tenant schemas
**Solution**: Run `python manage.py migrate_schemas`
