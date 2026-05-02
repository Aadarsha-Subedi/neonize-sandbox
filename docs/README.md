# Django Backend - Multi-Tenancy Application

A multi-tenant Django application built with DRF, PostgreSQL, and Redis.

## Features

- **Multi-Tenancy**: Same database, multiple schemas with sub-folder based approach using `django-tenant-schemas`
- **Django REST Framework**: RESTful API support
- **PostgreSQL**: Robust database backend
- **Redis**: Caching and session management
- **Docker Compose**: Containerized PostgreSQL and Redis services
- **Environment Configuration**: All settings loaded from `.env` with no fallback values

## Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) package manager
- Docker and Docker Compose

## Setup

### 1. Environment Configuration

Copy the example environment file and update with your values:

```bash
cp .env.example .env
```

Edit `.env` and set your desired values for:
- `DEBUG`: Set to `False` in production
- `SECRET_KEY`: Generate a secure key for production
- `DB_*`: PostgreSQL connection details
- `REDIS_*`: Redis connection details
- `CORS_ALLOWED_ORIGINS`: Frontend URLs

**Note**: All environment variables are required with NO fallback values.

### 2. Start Docker Services

```bash
docker-compose up -d
```

This will start:
- PostgreSQL (port 5432)
- Redis (port 6379)

Verify containers are running:

```bash
docker-compose ps
```

### 3. Install Dependencies

The dependencies are managed through `uv` and `pyproject.toml`.

### 4. Database Migrations

Create the initial schema:

```bash
uv run python manage.py migrate_schemas --shared
uv run python manage.py migrate_schemas
```

### 5. Create a Tenant

```bash
uv run python manage.py shell
```

Then in the Django shell:

```python
from django_tenants.utils.tenant_model import get_tenant_model
Tenant = get_tenant_model()

tenant = Tenant.objects.create(
    name='Tenant 1',
    domain_url='tenant1.localhost'
)
```

### 6. Run Development Server

```bash
uv run python manage.py runserver
```

The server will be available at `http://localhost:8000`

## Project Structure

```
backend/
├── .env                 # Environment variables (not in git)
├── .env.example        # Example environment template
├── config/             # Django project settings
│   ├── settings.py     # Multi-tenant & services configuration
│   ├── urls.py         # URL routing
│   ├── wsgi.py         # WSGI application
│   └── asgi.py         # ASGI application
├── tenants/            # Multi-tenancy app
│   ├── models.py       # Tenant models
│   ├── serializers.py  # DRF serializers
│   └── views.py        # DRF views
├── manage.py           # Django management script
├── docker-compose.yml  # PostgreSQL & Redis services
├── pyproject.toml      # uv project configuration
└── README.md          # This file
```

## Multi-Tenancy

The application uses `django-tenant-schemas` for multi-tenancy with:
- **Same Database**: All tenants share one PostgreSQL database
- **Multiple Schemas**: Each tenant has its own schema
- **Sub-folder Approach**: Access tenants via subdomains or paths

### Tenant Operations

#### List all tenants:
```bash
uv run python manage.py shell
```

```python
from django_tenants.utils.tenant_model import get_tenant_model
Tenant = get_tenant_model()
Tenant.objects.all()
```

#### Run migrations for all tenants:
```bash
uv run python manage.py migrate_schemas
```

#### Run management command on specific tenant:
```bash
uv run python manage.py tenant_command shell --schema=tenant1
```

## API

Access the API at `http://localhost:8000/api/`

### Authentication

The API uses JWT (JSON Web Token) based authentication.

**Signup (Register a new account):**
```bash
curl -X POST http://localhost:8000/api/auth/signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword@123",
    "password2": "SecurePassword@123",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

Response:
```json
{
  "message": "User registered successfully",
  "user": { "id": 1, "email": "user@example.com", ... }
}
```

**Login (Get tokens):**
```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword@123"
  }'
```

Response includes `access` and `refresh` tokens:
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": { "id": 1, "email": "user@example.com", ... }
}
```

**Using the access token to make API requests:**
```bash
curl -X GET http://localhost:8000/api/tenants/ \
  -H "Authorization: Bearer {your_access_token}"
```

**Refreshing an access token when it expires:**
```bash
curl -X POST http://localhost:8000/api/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "{your_refresh_token}"}'
```

For detailed authentication documentation, see [AUTHENTICATION.md](AUTHENTICATION.md)

**Test Credentials:**
- Email: `test@yopmail.com`
- Password: `Test@123`

### CORS

CORS is configured for the domains specified in `CORS_ALLOWED_ORIGINS`.

## Services

### PostgreSQL

- **Host**: localhost
- **Port**: 5432 (configurable via `DB_PORT`)
- **Database**: `neonize_db` (configurable via `DB_NAME`)
- **User**: `postgres` (configurable via `DB_USER`)
- **Password**: Set via `DB_PASSWORD`

### Redis

- **Host**: localhost
- **Port**: 6379 (configurable via `REDIS_PORT`)
- **URL**: `redis://default:password@host:port/0` (set via `REDIS_URL`)
- **Password**: Set via `REDIS_PASSWORD`

## Development

### Add a new app

```bash
uv run python manage.py startapp myapp
```

Add the app to `INSTALLED_APPS` in `config/settings.py`.

### Create migrations

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate_schemas
```

### Run tests

```bash
uv run python manage.py test
```

## Production Deployment

1. **Security**: Set `DEBUG = False` in `.env`
2. **Secret Key**: Generate a strong `SECRET_KEY`
3. **Allowed Hosts**: Configure `ALLOWED_HOSTS` properly
4. **HTTPS**: Configure CORS for HTTPS origins
5. **Database**: Use a managed PostgreSQL service
6. **Redis**: Use a managed Redis service
7. **Static Files**: Configure proper static file serving
8. **Migrations**: Run migrations before deployment

## Troubleshooting

### Connection refused errors
- Verify Docker containers are running: `docker-compose ps`
- Check if ports 5432 and 6379 are not already in use
- Verify `.env` variables match Docker Compose configuration

### Migration errors
- Ensure PostgreSQL container is healthy: `docker-compose logs postgres`
- Run migrations with proper schema: `uv run python manage.py migrate_schemas --shared`

### Tenant not found
- Verify tenant exists in the database
- Check tenant domain configuration

## License

MIT
