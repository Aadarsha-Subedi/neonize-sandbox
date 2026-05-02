# DATABASE_URL Configuration

## Overview

The project uses **django-environ** to manage database credentials through a **PostgreSQL DSN (Data Source Name)** format. This approach solves a critical problem: the Neonize library (WhatsApp engine) runs as a separate Go process that cannot access Django's ORM or settings. It needs a raw connection string to store WhatsApp encryption keys and session tokens directly in the database.

## What is a DSN?

A DSN (Data Source Name) is a single connection string that contains all database credentials:

```
postgresql://user:password@host:port/database
```

**Before:** Managing 5 separate variables
```python
DB_HOST=localhost
DB_PORT=5432
DB_NAME=neonize
DB_USER=neonize
DB_PASSWORD=neonize
```

**After:** One unified variable
```
DATABASE_URL=postgresql://neonize:neonize@localhost:5432/neonize
```

## Files Modified/Created

### 1. **`.env`** - Project environment file
Contains the `DATABASE_URL` in DSN format:
```bash
DATABASE_URL=postgresql://neonize:neonize@localhost:5432/neonize
```

### 2. **`.env.example`** - Template for developers
Updated to show the DSN format and explain its purpose for Neonize Worker.

### 3. **`config/settings.py`** - Django settings
- Imports `django-environ` and initializes `Env()`
- Parses `DATABASE_URL` using `env.db()` 
- Extracts individual connection parameters for `tenant_schemas.postgresql_backend`

**Key section:**
```python
import environ

env = environ.Env()
environ.Env.read_env(str(Path(__file__).resolve().parent.parent / '.env'))

_db_config = env.db(default='postgresql://neonize:neonize@localhost:5432/neonize')

DATABASES = {
    'default': {
        'ENGINE': 'tenant_schemas.postgresql_backend',
        'NAME': _db_config['NAME'],
        'USER': _db_config['USER'],
        'PASSWORD': _db_config['PASSWORD'],
        'HOST': _db_config['HOST'],
        'PORT': _db_config['PORT'],
    }
}
```

### 4. **`config/utils.py`** - Helper functions for Neonize Worker
Provides clean API for accessing database credentials:

```python
from config.utils import (
    get_database_url,           # Raw DSN string
    get_database_credentials,   # Parsed credentials dict
    get_neonize_session_name    # Tenant-scoped session names
)
```

## How Django Uses It

Django's ORM automatically extracts individual components from the DSN:

```python
from django.conf import settings

settings.DATABASES['default']  # Fully configured for Django
# {
#     'ENGINE': 'tenant_schemas.postgresql_backend',
#     'NAME': 'neonize',
#     'USER': 'neonize',
#     'PASSWORD': 'neonize',
#     'HOST': 'localhost',
#     'PORT': 5432,
# }
```

## How Neonize Worker Uses It

The Neonize Go engine accesses the raw DSN string directly:

```python
from config.utils import get_database_url
from neonize.client import NewClient

dsn = get_database_url()
print(dsn)  # postgresql://neonize:neonize@localhost:5432/neonize

# Initialize Neonize client for tenant
client = NewClient(dsn, props="tenant_1_whatsapp_session")
```

## Utility Functions

### `get_database_url()`
Returns the raw PostgreSQL DSN string for Neonize:

```python
from config.utils import get_database_url

dsn = get_database_url()
# Returns: postgresql://neonize:neonize@localhost:5432/neonize
```

### `get_database_credentials()`
Parses the DSN into individual components:

```python
from config.utils import get_database_credentials

creds = get_database_credentials()
# {
#     'host': 'localhost',
#     'port': 5432,
#     'user': 'neonize',
#     'password': 'neonize',
#     'database': 'neonize',
# }

conn = psycopg2.connect(**creds)  # Can use with raw drivers
```

### `get_neonize_session_name(tenant_schema_name)`
Generates tenant-scoped Neonize session identifiers:

```python
from config.utils import get_neonize_session_name

session = get_neonize_session_name('tenant_1')
# Returns: tenant_1_whatsapp_session
```

## Database Credentials Management

### Development
Edit `.env` in the project root:
```bash
DATABASE_URL=postgresql://neonize:neonize@localhost:5432/neonize
```

### Docker Compose
The `docker-compose.yml` still uses individual environment variables for container setup, but they must align with the DSN:

```yaml
services:
  postgres:
    environment:
      POSTGRES_USER: ${DB_USER}          # Must match DSN user
      POSTGRES_PASSWORD: ${DB_PASSWORD}  # Must match DSN password
      POSTGRES_DB: ${DB_NAME}            # Must match DSN database
```

Keep `.env` updated so both work together:
```bash
DB_USER=neonize
DB_PASSWORD=neonize
DB_NAME=neonize
DATABASE_URL=postgresql://neonize:neonize@localhost:5432/neonize
```

### Production
For production deployments:

1. Set `DATABASE_URL` in your deployment environment (AWS RDS, Heroku, etc.)
2. Docker/K8s will read it automatically
3. Both Django and Neonize Worker will use the same credentials

Example with AWS RDS:
```bash
DATABASE_URL=postgresql://admin:secure_password@prod-db.aws.rds.amazonaws.com:5432/neonize_prod
```

## Common Issues

### Error: "DATABASE_URL environment variable is not set"
**Solution:** Ensure `.env` file exists in the backend root directory with `DATABASE_URL` defined.

### Database Password contains special characters
**Solution:** URL-encode the password in the DSN:
```bash
# If password is: my@pass#word
DATABASE_URL=postgresql://user:my%40pass%23word@localhost:5432/db
```

### Django connects but Neonize Worker fails
**Cause:** Mismatched credentials between DSN and actual database
**Solution:** Verify both values match:
```bash
# .env must have these synchronized:
DB_USER=neonize
DB_PASSWORD=neonize
DATABASE_URL=postgresql://neonize:neonize@localhost:5432/neonize
```

## Testing

Verify the configuration in Django shell:

```bash
python manage.py shell
```

```python
from config.utils import get_database_url, get_database_credentials
from django.conf import settings

# Test DSN parsing
dsn = get_database_url()
print(f"DSN: {dsn}")

# Test credential extraction
creds = get_database_credentials()
print(f"Credentials: {creds}")

# Verify Django config
print(f"Django uses: {settings.DATABASES['default']}")
```

## References

- [django-environ Documentation](https://django-environ.readthedocs.io/)
- [PostgreSQL Connection Strings](https://www.postgresql.org/docs/current/libpq-connect.html#LIBPQ-CONNSTRING)
- [Neonize Documentation](https://github.com/kelompok-amanah/neonize) (Go WhatsApp library)
