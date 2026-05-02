# Tenant-Scoped Authentication Architecture

## Overview

The application has been restructured to implement a **tenant subfolder/domain-based approach** with the following characteristics:

1. **Single User Per Tenant**: Each tenant has exactly one user account with email and password
2. **Schema-Per-Tenant Database**: Each tenant gets its own PostgreSQL schema for data isolation
3. **Tenant-Scoped Authentication**: Login credentials are managed per tenant
4. **Tenant-Level WhatsApp Integration**: Each tenant has independent WhatsApp accounts

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         PUBLIC SCHEMA                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Tenant Model (tenants_tenant)                            │   │
│  │ ────────────────────────────────────────────────────────  │   │
│  │ - id (PK)                                                 │   │
│  │ - name                                                    │   │
│  │ - email (UNIQUE) ← Tenant's single user email            │   │
│  │ - password_hash ← Hashed tenant password                 │   │
│  │ - domain_url (UNIQUE) ← tenant1.example.com              │   │
│  │ - schema_name (UNIQUE) ← tenant_1                        │   │
│  │ - description                                             │   │
│  │ - created_at, updated_at                                 │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ WhatsAppAccount Model (integrations_whatsappaccount)     │   │
│  │ ────────────────────────────────────────────────────────  │   │
│  │ - id (PK)                                                 │   │
│  │ - tenant_id (FK → Tenant) ← Links to specific tenant      │   │
│  │ - phone_number                                            │   │
│  │ - session_id                                              │   │
│  │ - status                                                  │   │
│  │ - qr_code_data                                            │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
    ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
    │  tenant_1    │   │  tenant_2    │   │  tenant_3    │
    │   (Schema)   │   │   (Schema)   │   │   (Schema)   │
    │ ──────────── │   │ ──────────── │   │ ──────────── │
    │ (App Models) │   │ (App Models) │   │ (App Models) │
    │ (Per-schema) │   │ (Per-schema) │   │ (Per-schema) │
    └──────────────┘   └──────────────┘   └──────────────┘
```

## Authentication Flow

### 1. Tenant Signup

**Endpoint**: `POST /api/auth/tenant-signup/` (public endpoint, no tenant routing needed)

**Request**:
```json
{
  "name": "My Company",
  "email": "admin@mycompany.com",
  "password": "SecurePassword123",
  "password2": "SecurePassword123",
  "domain_url": "mycompany.example.com",
  "schema_name": "mycompany",
  "description": "Optional company description"
}
```

**Process**:
1. Validate input (email unique, domain_url unique, schema_name unique)
2. Create `Tenant` record in public schema
3. Hash and store password in `password_hash` field
4. PostgreSQL schema is auto-created by `django-tenant-schemas`
5. WhatsApp integration models are migrated into the new schema

**Response** (201 Created):
```json
{
  "id": 1,
  "name": "My Company",
  "email": "admin@mycompany.com",
  "domain_url": "mycompany.example.com",
  "schema_name": "mycompany",
  "created_at": "2024-05-02T00:00:00Z",
  "message": "Tenant created successfully. Access your account at https://mycompany.example.com"
}
```

### 2. Tenant Login

**Endpoint**: `POST /api/auth/tenant-login/` (accessed via tenant domain)

**Access Pattern**: 
- `https://mycompany.example.com/api/auth/tenant-login/`
- Middleware identifies tenant from subdomain and routes to correct schema

**Request**:
```json
{
  "email": "admin@mycompany.com",
  "password": "SecurePassword123"
}
```

**Process**:
1. Middleware identifies tenant from domain (`mycompany.example.com` → `Tenant(id=1)`)
2. Request attaches `tenant` object to `request.tenant`
3. Serializer retrieves Tenant from `request.tenant` (not from email lookup)
4. Verifies email matches tenant's email
5. Verifies password against `password_hash`
6. Generates JWT tokens with tenant metadata

**Response** (200 OK):
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "tenant": {
    "id": 1,
    "name": "My Company",
    "email": "admin@mycompany.com",
    "domain_url": "mycompany.example.com",
    "schema_name": "mycompany"
  }
}
```

**JWT Token Claims**:
```json
{
  "token_type": "access",
  "exp": 1234567890,
  "iat": 1234567800,
  "tenant_id": 1,
  "schema_name": "mycompany",
  "email": "admin@mycompany.com"
}
```

## API Endpoints

### Public Endpoints (No tenant context required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/tenant-signup/` | Create new tenant account |
| POST | `/api/auth/signup/` | Create legacy user account (deprecated) |
| POST | `/api/auth/login/` | Legacy login (deprecated) |
| POST | `/api/auth/token/refresh/` | Refresh JWT tokens |

### Tenant-Scoped Endpoints

Access these via tenant's domain: `https://tenantname.example.com/api/...`

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/tenant-login/` | Login to tenant | None |
| GET | `/api/integrations/whatsapp-accounts/` | List WhatsApp accounts | JWT |
| POST | `/api/integrations/whatsapp-accounts/` | Create WhatsApp connection | JWT |
| GET | `/api/integrations/whatsapp-accounts/{id}/` | Get WhatsApp account details | JWT |

## Domain Routing

The application uses `django-tenant-schemas` middleware to route requests based on domain:

```
Request: https://mycompany.example.com/api/auth/tenant-login/
                    ↓
TenantMiddleware routes to schema: mycompany
                    ↓
Database queries use `mycompany` schema for tenant-specific data
                    ↓
Public schema (containing Tenant model) is always accessible
```

### Configuration

In `settings.py`:
```python
MIDDLEWARE = [
    'tenant_schemas.middleware.TenantMiddleware',  # ← Must be first
    # ... other middleware
]

DATABASE_ROUTERS = ['tenant_schemas.routers.TenantSyncRouter']

TENANT_MODEL = "tenants.Tenant"
```

## WhatsApp Integration Per Tenant

Each tenant's WhatsApp integration is isolated:

1. **WhatsAppAccount records** in public schema link to a specific tenant
2. **Neonize sessions** are scoped per tenant (using tenant schema name)
3. **Worker processes** read Tenant model to identify active connections
4. **Data isolation**: One tenant cannot see another tenant's WhatsApp messages

```python
# Example: Get WhatsApp accounts for current tenant
tenant = request.tenant  # Set by middleware
whatsapp_accounts = WhatsAppAccount.objects.filter(tenant=tenant)

# Session ID includes tenant info
session_id = f"{tenant.schema_name}_whatsapp_session_{phone_number}"
```

## Database Schema Structure

### Public Schema Tables
- `tenants_tenant` - Tenant records with email/password
- `integrations_whatsappaccount` - WhatsApp connections (links to tenants)
- Django system tables (auth_user, django_migrations, etc.)

### Per-Tenant Schema Tables (e.g., `mycompany`)
- `rest_framework_authtoken_token` - Token table (if needed)
- WhatsApp data tables (created by Neonize)
- Custom app models (created by migrations in TENANT_APPS)

## Environment Variables

```bash
# Multi-tenancy setup
DATABASE_URL=postgresql://user:password@localhost:5432/neonize
TENANT_MODEL=tenants.Tenant

# Email for new tenants (first signup)
DEFAULT_ADMIN_EMAIL=admin@mycompany.com

# Domain configuration
ALLOWED_HOSTS=*.example.com,example.com
CORS_ALLOWED_ORIGINS=https://*.example.com,https://example.com
```

## DNS/Domain Configuration

For local development, add to `/etc/hosts`:
```
127.0.0.1 mycompany.example.com
127.0.0.1 tenant2.example.com
127.0.0.1 example.com
```

For production, configure wildcard DNS:
```
*.example.com  A  your.server.ip
```

## Migration Path

If migrating from the old system:

1. Create new Tenant records with email/password from existing users
2. Migrate user data into tenant schemas
3. Update frontend to use new endpoints
4. Keep old endpoints for backward compatibility

## Security Considerations

1. **Password Hashing**: Uses Django's PBKDF2 algorithm
2. **JWT Tokens**: Include tenant context for server-side validation
3. **Schema Isolation**: PostgreSQL handles data separation
4. **CORS**: Configured per tenant domain
5. **HTTPS**: Recommended for all production deployments

## Troubleshooting

### Tenant not recognized
- Verify domain_url in Tenant record matches request domain
- Check ALLOWED_HOSTS includes tenant domain
- Ensure TenantMiddleware is first in MIDDLEWARE list

### Login returns "Unable to identify tenant"
- Verify accessing from correct tenant domain
- Check request.tenant is set by middleware
- Verify Tenant record exists in public schema

### WhatsApp integration not working
- Verify WhatsAppAccount.tenant_id points to correct Tenant
- Check Neonize session_id includes correct schema name
- Verify worker has access to tenant schema
