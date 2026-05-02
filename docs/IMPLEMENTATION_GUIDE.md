# Tenant-Scoped Architecture - Complete Implementation Guide

## Overview

Your application has been restructured from a global multi-user system to a **single-user-per-tenant** architecture with the following key changes:

### Key Changes

| Aspect | Before | After |
|--------|--------|-------|
| **User Model** | Django's `auth_user` (global) | Tenant credentials stored in `Tenant` model (public schema) |
| **Authentication** | Global email/password for all users | Per-tenant email/password in `Tenant` record |
| **Database Schema** | Shared across all users | One schema per tenant (schema-per-tenant multi-tenancy) |
| **Signup** | Create user only | Create Tenant + auto-create schema + store credentials |
| **Login** | Global login endpoint | Tenant-scoped login (routed by domain) |
| **WhatsApp Integration** | Could be global or tenant-scoped | Exclusively tenant-scoped (WhatsAppAccount linked to Tenant) |
| **Data Isolation** | Logical (via user_id) | Physical (separate PostgreSQL schemas) |
| **Scalability** | Single database schema grows | Schemas added/removed per tenant |

## Architecture Diagram

```
┌────────────────────────────────────────────────────────────────┐
│                    REQUEST FLOW                                │
└────────────────────────────────────────────────────────────────┘

1. USER SIGNUP (Public Endpoint)
   POST /api/auth/tenant-signup/
   {
     "name": "Company",
     "email": "admin@company.com",
     "password": "...",
     "domain_url": "company.example.com",
     "schema_name": "company"
   }
                    ↓
   ┌─────────────────────────────────────┐
   │ 1. Validate input (email, domain,   │
   │    schema unique)                   │
   │ 2. Create Tenant in public schema   │
   │ 3. Hash password via Django         │
   │ 4. PostgreSQL creates schema        │
   │    (via django-tenant-schemas)      │
   │ 5. Migrate TENANT_APPS to new       │
   │    schema (if auto_create_schema)   │
   └─────────────────────────────────────┘
                    ↓
   ✓ Tenant created with isolated schema


2. USER LOGIN (Tenant-Scoped Endpoint)
   POST /api/auth/tenant-login/
   (accessed from: https://company.example.com/api/auth/tenant-login/)
                    ↓
   ┌─────────────────────────────────────┐
   │ TenantMiddleware (line 1 in stack):│
   │ - Extract domain from request       │
   │ - Query: Tenant.objects.get(       │
   │    domain_url='company.example.com')│
   │ - Set: request.tenant = Tenant()    │
   │ - Set: search_path = schema_name    │
   └─────────────────────────────────────┘
                    ↓
   ┌─────────────────────────────────────┐
   │ TenantLoginView:                   │
   │ - Get request.tenant (set by       │
   │   middleware)                      │
   │ - Verify email matches tenant      │
   │ - Check password (tenant.          │
   │   check_password())                │
   │ - Generate JWT with tenant_id      │
   │   and schema_name claims           │
   └─────────────────────────────────────┘
                    ↓
   ✓ JWT tokens returned with tenant context


3. WHATSAPP API (Requires JWT, Tenant-Scoped)
   GET /api/integrations/whatsapp-accounts/
   (from: https://company.example.com, with JWT)
                    ↓
   ┌─────────────────────────────────────┐
   │ TenantMiddleware:                  │
   │ - Sets request.tenant (as above)   │
   │ - Sets search_path = schema        │
   └─────────────────────────────────────┘
                    ↓
   ┌─────────────────────────────────────┐
   │ JWTAuthentication:                 │
   │ - Validates JWT token              │
   │ - Extracts tenant_id, schema_name  │
   │ - Sets request.user (or similar)   │
   └─────────────────────────────────────┘
                    ↓
   ┌─────────────────────────────────────┐
   │ WhatsAppAccountViewSet:            │
   │ - get_queryset() filters by        │
   │   request.tenant                   │
   │ - Only returns accounts for THIS   │
   │   tenant                           │
   │ - Database queries use search_path │
   │   (schema isolation)               │
   └─────────────────────────────────────┘
                    ↓
   ✓ Only tenant's WhatsApp accounts returned
```

## Database Schema Changes

### Public Schema Tables (Unchanged Access Pattern)

```sql
-- Tenant with single user per tenant
CREATE TABLE tenants_tenant (
  id SERIAL PRIMARY KEY,
  name VARCHAR(100),
  email VARCHAR(254) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  domain_url VARCHAR(100) UNIQUE NOT NULL,
  schema_name VARCHAR(63) UNIQUE NOT NULL,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);

-- WhatsApp accounts linked to tenants
CREATE TABLE integrations_whatsappaccount (
  id SERIAL PRIMARY KEY,
  tenant_id INTEGER REFERENCES tenants_tenant(id),
  phone_number VARCHAR(20) UNIQUE,
  session_id VARCHAR(100) UNIQUE,
  status VARCHAR(20),
  qr_code_data TEXT,
  created_at TIMESTAMP,
  last_connected TIMESTAMP,
  updated_at TIMESTAMP
);

CREATE INDEX idx_whatsapp_tenant_status ON integrations_whatsappaccount(tenant_id, status);
CREATE INDEX idx_whatsapp_session ON integrations_whatsappaccount(session_id);
```

### Tenant Schemas (Dynamically Created Per Tenant)

```sql
-- Example: company schema (created per tenant)
CREATE SCHEMA company;

-- Each tenant schema gets:
-- 1. REST framework token table (if needed)
CREATE TABLE company.authtoken_token (
  key VARCHAR(40) PRIMARY KEY,
  user_id INTEGER,
  created TIMESTAMP
);

-- 2. WhatsApp-related tables from migrations in TENANT_APPS
-- 3. Any custom models you add to TENANT_APPS

-- Verify:
\dn  -- List all schemas
SELECT schemaname FROM pg_catalog.pg_namespace WHERE schemaname = 'company';
```

## Configuration Checklist

- [ ] **1. Settings Updated**
  - [x] TENANT_MODEL = "tenants.Tenant"
  - [x] TenantMiddleware is first in MIDDLEWARE
  - [x] DATABASE_ROUTERS includes TenantSyncRouter
  - [ ] Check ALLOWED_HOSTS includes *.example.com

- [ ] **2. Tenant Model Updated**
  - [x] Added email field
  - [x] Added password_hash field
  - [x] Added set_password() method
  - [x] Added check_password() method

- [ ] **3. Serializers Created**
  - [x] TenantSignupSerializer (creates tenant with schema)
  - [x] TenantLoginSerializer (validates against tenant)

- [ ] **4. Views Created**
  - [x] TenantSignupView (POST /api/auth/tenant-signup/)
  - [x] TenantLoginView (POST /api/auth/tenant-login/)
  - [x] Updated WhatsAppAccountViewSet

- [ ] **5. URLs Updated**
  - [x] Added tenant-signup endpoint
  - [x] Added tenant-login endpoint

- [ ] **6. Migrations Created**
  - [x] Migration 0002 adds email and password_hash to Tenant

- [ ] **7. Environment Setup**
  - [ ] Update ALLOWED_HOSTS in .env
  - [ ] Configure DNS/hosts for local testing
  - [ ] Set DATABASE_URL correctly

## Step-by-Step Implementation

### Step 1: Apply Migrations

```bash
cd /path/to/backend

# Create migrations for all apps
python manage.py makemigrations

# Apply migrations to public schema
python manage.py migrate

# Create initial tenant schemas if any
python manage.py migrate_schemas
```

### Step 2: Configure Local Testing Domains

```bash
# Edit /etc/hosts
sudo nano /etc/hosts

# Add entries:
127.0.0.1 localhost
127.0.0.1 example.com
127.0.0.1 tenant1.example.com
127.0.0.1 tenant2.example.com
127.0.0.1 acme.example.com
127.0.0.1 techcorp.example.com
```

### Step 3: Test Tenant Signup

```bash
# Run the test script
python test_tenant_auth.py

# Or manually:
curl -X POST http://localhost:8000/api/auth/tenant-signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Tenant",
    "email": "admin@test.com",
    "password": "TestPass123!",
    "password2": "TestPass123!",
    "domain_url": "test.example.com",
    "schema_name": "test"
  }'
```

### Step 4: Test Tenant Login

```bash
# From the tenant domain
curl -X POST http://test.example.com:8000/api/auth/tenant-login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@test.com",
    "password": "TestPass123!"
  }'
```

### Step 5: Test WhatsApp Integration

```bash
# Get WhatsApp accounts for this tenant
TOKEN="<access_token_from_login>"

curl -X GET http://test.example.com:8000/api/integrations/whatsapp-accounts/ \
  -H "Authorization: Bearer $TOKEN"
```

## File Changes Summary

### Modified Files
1. [tenants/models.py](tenants/models.py) - Added email/password fields to Tenant
2. [tenants/serializers.py](tenants/serializers.py) - Added TenantSignupSerializer, TenantLoginSerializer
3. [tenants/views.py](tenants/views.py) - Added TenantSignupView, TenantLoginView, updated views
4. [tenants/urls.py](tenants/urls.py) - Added new endpoints
5. [integrations/views.py](integrations/views.py) - Updated to filter by tenant
6. [integrations/serializers.py](integrations/serializers.py) - Made tenant read-only

### Created Files
1. [tenants/migrations/0002_tenant_user_credentials.py](tenants/migrations/0002_tenant_user_credentials.py) - Migration
2. [docs/TENANT_AUTH_ARCHITECTURE.md](docs/TENANT_AUTH_ARCHITECTURE.md) - Full architecture doc
3. [docs/TENANT_AUTH_QUICKSTART.md](docs/TENANT_AUTH_QUICKSTART.md) - Quick start guide
4. [test_tenant_auth.py](test_tenant_auth.py) - Updated test script

## Frontend Integration Changes

### Before (Old Flow)
```javascript
// Login to global system
async function globalLogin(email, password) {
  const response = await fetch('/api/auth/login/', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  return response.json(); // { access, refresh, user }
}

// Access was user-scoped
GET /api/integrations/whatsapp-accounts/
```

### After (New Flow)
```javascript
// User enters tenant domain and credentials
async function tenantSignup(formData) {
  // Available from localhost (no tenant context needed)
  const response = await fetch(
    'http://localhost:8000/api/auth/tenant-signup/',
    { method: 'POST', body: JSON.stringify(formData) }
  );
  const tenant = await response.json();
  
  // Redirect to tenant domain
  window.location.href = `https://${tenant.domain_url}`;
}

// Login from tenant domain
async function tenantLogin(email, password) {
  // Now accessing from https://tenant.example.com
  const response = await fetch(
    `/api/auth/tenant-login/`,  // Same domain as frontend
    { method: 'POST', body: JSON.stringify({ email, password }) }
  );
  return response.json(); // { access, refresh, tenant }
}

// WhatsApp access is still tenant-scoped
// But now the tenant is determined by domain, not token claims
GET /api/integrations/whatsapp-accounts/  // Uses tenant from domain
```

## Common Issues & Solutions

### Issue: "Tenant not found" during login
**Cause**: Domain not matching domain_url in Tenant record
**Solution**: 
```bash
# Check domain_url
psql -d neonize -c "SELECT id, domain_url, schema_name FROM tenants_tenant;"

# Verify request domain matches
curl -X POST http://CORRECT_DOMAIN:8000/api/auth/tenant-login/ ...
```

### Issue: "Unable to identify tenant"
**Cause**: TenantMiddleware not set or request.tenant not attached
**Solution**:
1. Check TenantMiddleware is first in MIDDLEWARE list
2. Verify settings.py has TENANT_MODEL = "tenants.Tenant"
3. Add debug: print(request.tenant) in view

### Issue: WhatsApp accounts showing 0 results
**Cause**: WhatsAppAccount.tenant not set when creating
**Solution**:
```python
# View should auto-set tenant via perform_create
# Verify:
psql -d neonize -c "SELECT id, tenant_id, phone_number FROM integrations_whatsappaccount;"
```

### Issue: Password hashing not working
**Cause**: check_password() called on non-Django hash
**Solution**: 
```python
# Correct way:
tenant = Tenant.objects.get(email='admin@test.com')
tenant.set_password('NewPassword')  # Hashes it
tenant.save()

# Verify:
tenant.check_password('NewPassword')  # Returns True
```

## Next Steps

1. **Run migrations**: `python manage.py migrate && python manage.py migrate_schemas`
2. **Test flow**: Run `python test_tenant_auth.py`
3. **Update frontend**: Modify login/signup to use new endpoints
4. **Configure DNS**: Set up *.example.com for production
5. **Monitor**: Check logs for "Tenant not found" errors

## Rollback (If Needed)

```bash
# Revert migration
python manage.py migrate tenants 0001

# This removes email and password_hash fields
# You'll need to restore from backup if you want the data
```

## Support Resources

- [Django Tenant Schemas Docs](https://django-tenant-schemas.readthedocs.io/)
- [JWT Authentication](https://django-rest-framework-simplejwt.readthedocs.io/)
- [Multi-tenancy Best Practices](https://en.wikipedia.org/wiki/Multitenancy)
