# Postman Collection Guide - Neonize Backend API v2

## Overview

This updated Postman collection reflects the new **tenant-scoped architecture** with single-user-per-tenant authentication. It includes comprehensive examples for all endpoints.

## Quick Start

### 1. Import into Postman

1. Open **Postman** desktop app
2. Click **Import** button (top-left)
3. Select **collection.json** and **environment.json** files from `postman/` folder
4. Select the **Neonize Backend Environment v2** from environment dropdown

### 2. Update Environment Variables

Before testing, update the environment variables in Postman:

**For Tenant Signup:**
- `base_url` - Keep as `http://localhost:8000/api`
- `tenant_name` - Change to your desired company name
- `tenant_email` - Change to tenant admin email
- `tenant_password` - Change to secure password
- `tenant_domain_url` - Change to tenant domain (e.g., `acme.example.com`)
- `tenant_schema_name` - Change to schema name (e.g., `acme`)

**For Tenant Login & APIs:**
- `tenant_base_url` - Set to your tenant domain with protocol/port (e.g., `http://mycompany.example.com:8000/api`)
- `access_token` - Will be auto-populated after login (paste token after manual login)
- `refresh_token` - Will be auto-populated after login

## Collection Structure

### 1. Tenant Authentication (Section 1)

**1.1 Tenant Signup** - Create a new tenant
- **Endpoint**: `POST /api/auth/tenant-signup/`
- **Auth**: None (public)
- **Purpose**: Create new tenant with email, password, domain, and schema
- **Response**: Tenant details with success message

**1.2 Tenant Login** - Get access token
- **Endpoint**: `POST /api/auth/tenant-login/` (accessed from tenant domain)
- **Auth**: None (but must be from tenant domain)
- **Purpose**: Authenticate and get JWT tokens
- **Important**: Change `{{tenant_base_url}}` to match tenant domain before requesting
- **Response**: Access token, refresh token, and tenant details

**1.3 Refresh Token** - Get new access token
- **Endpoint**: `POST /api/auth/token/refresh/`
- **Auth**: None (uses refresh token in body)
- **Purpose**: Generate new access token when expired
- **Response**: New access token

### 2. WhatsApp Integration (Section 2)

All endpoints require authentication and are **tenant-scoped** (auto-filtered by tenant domain)

**2.1 List WhatsApp Accounts**
- `GET /api/integrations/whatsapp-accounts/`
- Returns only accounts for current tenant

**2.2 Create WhatsApp Account**
- `POST /api/integrations/whatsapp-accounts/`
- Tenant auto-assigned from request domain
- Fields: phone_number, session_id

**2.3 Get Account Details**
- `GET /api/integrations/whatsapp-accounts/{id}/`
- Returns account details

**2.4 Update Account**
- `PATCH /api/integrations/whatsapp-accounts/{id}/`
- Update phone_number or session_id

**2.5 Update Status**
- `PATCH /api/integrations/whatsapp-accounts/{id}/update_status/`
- Update status: DISCONNECTED, CONNECTING, CONNECTED

**2.6 Update QR Code**
- `PATCH /api/integrations/whatsapp-accounts/{id}/update_qr_code/`
- Update QR code image data

**2.7 Active Accounts**
- `GET /api/integrations/whatsapp-accounts/active/`
- Returns only CONNECTED accounts

**2.8 Accounts by Status**
- `GET /api/integrations/whatsapp-accounts/by_status/?status=CONNECTING`
- Filter by status

**2.9 Delete Account**
- `DELETE /api/integrations/whatsapp-accounts/{id}/`
- Permanently remove account

### 3. Legacy Authentication (Section 3)

Deprecated endpoints kept for backward compatibility. **Use Tenant Authentication instead**.

## Workflow Example

### Step 1: Signup New Tenant

1. Go to **1. Tenant Authentication** → **1.1 Tenant Signup**
2. Update environment variables:
   - `tenant_name`: "Acme Corp"
   - `tenant_email`: "admin@acmecorp.com"
   - `tenant_password`: "AcmePass@123"
   - `tenant_domain_url`: "acmecorp.example.com"
   - `tenant_schema_name`: "acmecorp"
3. Click **Send**
4. Copy response for reference

### Step 2: Setup /etc/hosts (for local testing)

```bash
sudo nano /etc/hosts

# Add entry:
127.0.0.1 acmecorp.example.com
```

### Step 3: Login to Tenant

1. Update environment variable:
   - `tenant_base_url`: "http://acmecorp.example.com:8000/api"
2. Go to **1.2 Tenant Login**
3. Click **Send**
4. Copy `access` token from response
5. Update environment variable:
   - `access_token`: [paste token here]

### Step 4: Create WhatsApp Account

1. Go to **2. WhatsApp Integration** → **2.2 Create WhatsApp Account**
2. Update request body if needed:
   - `phone_number`: "+1234567890"
   - `session_id`: "acmecorp-whatsapp-session"
3. Click **Send**
4. Response shows created account

### Step 5: List Tenant's WhatsApp Accounts

1. Go to **2.1 List WhatsApp Accounts**
2. Click **Send**
3. Only tenant's accounts are returned

### Step 6: Update Account Status

1. Go to **2.5 Update Account Status**
2. Change `{{whatsapp_account_id}}` if needed
3. Update body: `"status": "CONNECTING"`
4. Click **Send**

## Environment Variables Reference

| Variable | Default | Purpose |
|----------|---------|---------|
| `base_url` | `http://localhost:8000/api` | Base API URL for public endpoints |
| `tenant_base_url` | `http://tenant1.example.com:8000/api` | Tenant's domain API URL |
| `access_token` | (empty) | JWT access token for authentication |
| `refresh_token` | (empty) | JWT refresh token |
| `tenant_name` | "My Company" | Tenant company name |
| `tenant_email` | "admin@mycompany.com" | Tenant admin email |
| `tenant_password` | "SecurePassword@123" | Tenant password |
| `tenant_domain_url` | "mycompany.example.com" | Tenant domain URL |
| `tenant_schema_name` | "mycompany" | Database schema name |
| `whatsapp_account_id` | "1" | WhatsApp account ID |
| `phone_number` | "+1234567890" | WhatsApp phone number |
| `session_id` | "neonize-session-unique-id" | Neonize session ID |
| `whatsapp_status` | "CONNECTING" | WhatsApp connection status |

## Common Tasks

### Create Multiple Tenants

1. Repeat Signup with different values for each:
   - tenant_name
   - tenant_email
   - tenant_domain_url
   - tenant_schema_name

2. Add /etc/hosts entries for each domain:
   ```
   127.0.0.1 tenant1.example.com
   127.0.0.1 tenant2.example.com
   127.0.0.1 tenant3.example.com
   ```

### Switch Between Tenants

Update `{{tenant_base_url}}` to point to different tenant domain:

```
# For Tenant 1
{{tenant_base_url}} = http://tenant1.example.com:8000/api

# For Tenant 2
{{tenant_base_url}} = http://tenant2.example.com:8000/api
```

### Handle Token Expiration

1. When access token expires, go to **1.3 Refresh Token**
2. Ensure `{{refresh_token}}` is set
3. Click **Send**
4. Copy new `access` token
5. Update `{{access_token}}` environment variable

### Debug Access Issues

If you get "Unable to identify tenant" error:

1. Verify `/etc/hosts` has the tenant domain
2. Confirm `{{tenant_base_url}}` matches the domain_url from signup
3. Check that TenantMiddleware is configured in Django settings

## Testing Checklist

- [ ] Import collection and environment into Postman
- [ ] Update environment variables
- [ ] Run Tenant Signup
- [ ] Run Tenant Login
- [ ] Copy access token to environment
- [ ] List WhatsApp Accounts
- [ ] Create WhatsApp Account
- [ ] Update Account Status
- [ ] Query by Status
- [ ] Refresh Token
- [ ] Test with multiple tenants

## Useful Notes

- All WhatsApp endpoints automatically filter by the current tenant (no manual filtering needed)
- JWT tokens include tenant context (tenant_id, schema_name, email)
- Each tenant has its own isolated PostgreSQL schema
- Domain routing is automatic via TenantMiddleware
- Old "Legacy" endpoints work but are deprecated

## Support

For issues or questions:
1. Check [TENANT_AUTH_ARCHITECTURE.md](../docs/TENANT_AUTH_ARCHITECTURE.md)
2. See [TENANT_AUTH_QUICKSTART.md](../docs/TENANT_AUTH_QUICKSTART.md)
3. Review [IMPLEMENTATION_GUIDE.md](../docs/IMPLEMENTATION_GUIDE.md)

---

**Collection Version**: v2 (Tenant-Scoped)  
**Updated**: May 2, 2026  
**Architecture**: Single-user-per-tenant, Schema-per-tenant, Domain-based routing
