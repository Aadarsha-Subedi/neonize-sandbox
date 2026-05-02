# Authentication & Authorization Documentation

## Overview

The API uses JWT (JSON Web Token) based authentication. The authentication flow has two steps:

1. **Signup** - Register a new account
2. **Login** - Authenticate and receive JWT tokens

## Token Types

- **`access_token`**: JWT token for accessing protected endpoints (60-minute lifetime)
- **`refresh_token`**: JWT token for obtaining new access tokens (7-day lifetime)  
- **`auth_token`**: Legacy DRF token authentication variable (for backward compatibility)

## Authentication Flow

### Step 1: Signup (Register New Account)

**Endpoint:** `POST /api/auth/signup/`

Create a new user account and receive a success confirmation.

#### Request Body
```json
{
  "email": "user@example.com",
  "password": "SecurePassword@123",
  "password2": "SecurePassword@123",
  "first_name": "John",
  "last_name": "Doe"
}
```

#### Required Fields
- `email`: User's email address (must be unique)
- `password`: Password (recommended 8+ characters)
- `password2`: Password confirmation (must match password)

#### Optional Fields
- `first_name`: User's first name
- `last_name`: User's last name

#### Response (201 Created)
```json
{
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "user@example.com",
    "first_name": "John",
    "last_name": "Doe"
  }
}
```

#### Example using cURL
```bash
curl -X POST http://localhost:8000/api/auth/signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "SecurePass@123",
    "password2": "SecurePass@123",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

#### Example using Python
```python
import requests

response = requests.post(
    'http://localhost:8000/api/auth/signup/',
    json={
        'email': 'newuser@example.com',
        'password': 'SecurePass@123',
        'password2': 'SecurePass@123',
        'first_name': 'John',
        'last_name': 'Doe'
    }
)

print(response.json())
```

### Step 2: Login (Authenticate & Get Tokens)

**Endpoint:** `POST /api/auth/login/`

Login with email and password to receive JWT tokens.

#### Request Body
```json
{
  "email": "user@example.com",
  "password": "SecurePassword@123"
}
```

#### Required Fields
- `email`: User's email address
- `password`: User's password

#### Response (200 OK)
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "user@example.com",
    "first_name": "John",
    "last_name": "Doe"
  }
}
```

#### Example using cURL
```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword@123"
  }'
```

#### Example using Python
```python
import requests

response = requests.post(
    'http://localhost:8000/api/auth/login/',
    json={
        'email': 'user@example.com',
        'password': 'SecurePassword@123'
    }
)

tokens = response.json()
access_token = tokens['access']
refresh_token = tokens['refresh']
print(f"Access Token: {access_token}")
print(f"Refresh Token: {refresh_token}")
```

## Using Tokens

### Access Protected Endpoints

All protected endpoints require a valid JWT access token in the `Authorization` header.

#### Format
```
Authorization: Bearer {access_token}
```

#### Example using cURL
```bash
curl -X GET http://localhost:8000/api/tenants/ \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

#### Example using Python
```python
import requests

headers = {
    'Authorization': f'Bearer {access_token}'
}

response = requests.get(
    'http://localhost:8000/api/tenants/',
    headers=headers
)

print(response.json())
```

### Refreshing an Expired Access Token

When your access token expires (after 60 minutes), use your refresh token to get a new one.

**Endpoint:** `POST /api/auth/token/refresh/`

#### Request Body
```json
{
  "refresh": "{your_refresh_token}"
}
```

#### Response (200 OK)
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Example using cURL
```bash
curl -X POST http://localhost:8000/api/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "your_refresh_token_here"}'
```

#### Example using Python
```python
import requests

response = requests.post(
    'http://localhost:8000/api/auth/token/refresh/',
    json={'refresh': refresh_token}
)

new_access_token = response.json()['access']
print(f"New Access Token: {new_access_token}")
```

## Test Credentials

A test account has been pre-created for development:

- **Email:** `test@yopmail.com`
- **Password:** `Test@123`

### Login with Test User
```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@yopmail.com",
    "password": "Test@123"
  }'
```

## Token Configuration

Default token lifetimes (configurable in `config/settings.py`):

- **Access Token Lifetime:** 60 minutes
- **Refresh Token Lifetime:** 7 days
- **Algorithm:** HS256 (HMAC with SHA-256)
- **Signing Key:** Django SECRET_KEY

## Error Responses

### Duplicate Email (400 Bad Request)
```json
{
  "email": ["An account with this email already exists."]
}
```

### Passwords Don't Match (400 Bad Request)
```json
{
  "password": ["Passwords must match."]
}
```

### Invalid Credentials (400 Bad Request)
```json
{
  "non_field_errors": ["Invalid email or password."]
}
```

### Missing Required Field (400 Bad Request)
```json
{
  "email": ["This field is required."],
  "password": ["This field is required."]
}
```

### Invalid/Expired Token (401 Unauthorized)
```json
{
  "detail": "Given token not valid for any token type"
}
```

### No Authentication (401 Unauthorized)
```json
{
  "detail": "Authentication credentials were not provided."
}
```

## Complete Workflow Example

```bash
#!/bin/bash

# 1. Signup a new user
echo "=== Step 1: Signup ==="
SIGNUP=$(curl -X POST http://localhost:8000/api/auth/signup/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "myuser@example.com",
    "password": "SecurePass@123",
    "password2": "SecurePass@123",
    "first_name": "My",
    "last_name": "User"
  }')
echo $SIGNUP | python -m json.tool

# 2. Login to get tokens
echo -e "\n=== Step 2: Login ==="
LOGIN=$(curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "myuser@example.com",
    "password": "SecurePass@123"
  }')
echo $LOGIN | python -m json.tool

# Extract tokens
ACCESS_TOKEN=$(echo $LOGIN | python -c "import sys, json; print(json.load(sys.stdin)['access'])")
REFRESH_TOKEN=$(echo $LOGIN | python -c "import sys, json; print(json.load(sys.stdin)['refresh'])")

# 3. Use access token to access protected endpoint
echo -e "\n=== Step 3: Access Protected Endpoint ==="
curl -X GET http://localhost:8000/api/tenants/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" | python -m json.tool

# 4. Refresh token when needed
echo -e "\n=== Step 4: Refresh Token ==="
REFRESH=$(curl -X POST http://localhost:8000/api/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d "{\"refresh\": \"$REFRESH_TOKEN\"}")
echo $REFRESH | python -m json.tool

# Extract new access token
NEW_ACCESS=$(echo $REFRESH | python -c "import sys, json; print(json.load(sys.stdin)['access'])")

# 5. Use new access token
echo -e "\n=== Step 5: Use New Access Token ==="
curl -X GET http://localhost:8000/api/tenants/ \
  -H "Authorization: Bearer $NEW_ACCESS" | python -m json.tool
```

## Security Best Practices

1. **Never share tokens** - Treat tokens like passwords
2. **HTTPS only** - Always use HTTPS in production (never HTTP)
3. **Secure storage** - Store tokens securely:
   - Web: Use secure HTTP-only cookies (not localStorage)
   - Mobile: Use secure storage libraries
   - Backend: Use environment variables or secret management
4. **Token expiration** - Access tokens expire after 60 minutes
5. **Refresh token rotation** - Implement in production for enhanced security
6. **Logout/Blacklist** - Consider implementing token blacklist for logout

## Troubleshooting

### "Invalid email or password"
- Check that email and password are correct
- Ensure you've signed up first

### "Token is invalid or expired"
- Your access token has expired
- Use the refresh token to get a new access token

### "An account with this email already exists"
- Use a different email for signup
- Or login if you already have an account

### "Passwords must match"
- Ensure `password` and `password2` fields are identical
- Check for typos

### "Authentication credentials were not provided"
- Add Authorization header with your access token
- Format: `Authorization: Bearer {access_token}`

## API Endpoints Summary

| Endpoint | Method | Authentication | Purpose |
|----------|--------|----------------|---------|
| `/api/auth/signup/` | POST | No | Register new account |
| `/api/auth/login/` | POST | No | Login and get tokens |
| `/api/auth/token/refresh/` | POST | No | Get new access token |
| `/api/tenants/` | GET | Yes (JWT) | List tenants |
| `/api/integrations/whatsapp-accounts/` | GET | Yes (JWT) | List WhatsApp accounts |

## Additional Resources

- Django REST Framework: https://www.django-rest-framework.org/
- Simple JWT: https://django-rest-framework-simplejwt.readthedocs.io/
- JWT.io: https://jwt.io/ (Decode and verify tokens)
