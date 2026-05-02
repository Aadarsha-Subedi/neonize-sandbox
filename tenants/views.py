from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Tenant
from .serializers import (
    TenantSerializer,
    TenantDetailSerializer,
    TenantSignupSerializer,
    TenantLoginSerializer,
    SignupSerializer,
    LoginSerializer,
)


class TenantSignupView(APIView):
    """
    Tenant signup endpoint - creates a new tenant with its own schema and single user account.
    
    This is the main entry point for creating new tenants. Each tenant gets:
    - A unique domain_url (e.g., tenant1.example.com)
    - A unique schema_name (e.g., tenant_1)
    - A single user account with email and password credentials
    
    POST /api/auth/tenant-signup/
    {
        "name": "My Company",
        "email": "admin@mycompany.com",
        "password": "SecurePassword123",
        "password2": "SecurePassword123",
        "domain_url": "mycompany.example.com",
        "schema_name": "mycompany",
        "description": "Optional description"
    }
    
    Response:
    {
        "id": 1,
        "name": "My Company",
        "email": "admin@mycompany.com",
        "domain_url": "mycompany.example.com",
        "schema_name": "mycompany",
        "created_at": "2024-05-02T00:00:00Z",
        "message": "Tenant created successfully. Access your account at https://mycompany.example.com"
    }
    """
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = TenantSignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tenant = serializer.save()

        return Response(
            {
                "id": tenant.id,
                "name": tenant.name,
                "email": tenant.email,
                "domain_url": tenant.domain_url,
                "schema_name": tenant.schema_name,
                "created_at": tenant.created_at,
                "message": f"Tenant created successfully. Access your account at https://{tenant.domain_url}",
            },
            status=status.HTTP_201_CREATED,
        )


class TenantLoginView(APIView):
    """
    Tenant-scoped login endpoint - authenticates a tenant user and returns JWT tokens.
    
    This endpoint should be accessed via the tenant's domain/subdomain (e.g., tenant1.example.com/api/auth/login/).
    The tenant is automatically identified from the request domain by middleware.
    
    POST /api/auth/login/  (accessed from tenant domain)
    {
        "email": "admin@mycompany.com",
        "password": "SecurePassword123"
    }
    
    Response:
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
    """
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = TenantLoginSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        tenant = serializer.validated_data["tenant"]

        # Generate JWT tokens for the tenant
        refresh = RefreshToken()
        # Add custom claims to token
        refresh["tenant_id"] = tenant.id
        refresh["schema_name"] = tenant.schema_name
        refresh["email"] = tenant.email

        access_token = refresh.access_token
        access_token["tenant_id"] = tenant.id
        access_token["schema_name"] = tenant.schema_name
        access_token["email"] = tenant.email

        return Response(
            {
                "access": str(access_token),
                "refresh": str(refresh),
                "tenant": {
                    "id": tenant.id,
                    "name": tenant.name,
                    "email": tenant.email,
                    "domain_url": tenant.domain_url,
                    "schema_name": tenant.schema_name,
                },
            },
            status=status.HTTP_200_OK,
        )


class SignupView(APIView):
    """
    Signup endpoint that creates a new user and returns a success message.
    
    POST /api/auth/signup/
    {
        "email": "user@example.com",
        "password": "SecurePassword123",
        "password2": "SecurePassword123",
        "first_name": "John",
        "last_name": "Doe"
    }
    
    Response:
    {
        "message": "User registered successfully",
        "user": {
            "id": 1,
            "email": "user@example.com",
            "first_name": "John",
            "last_name": "Doe"
        }
    }
    """
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        # Validate and create the user
        signup_serializer = SignupSerializer(data=request.data)
        signup_serializer.is_valid(raise_exception=True)
        user = signup_serializer.save()

        return Response(
            {
                "message": "User registered successfully",
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """
    Login endpoint that authenticates user and returns JWT tokens.
    
    POST /api/auth/login/
    {
        "email": "user@example.com",
        "password": "SecurePassword123"
    }
    
    Response:
    {
        "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
        "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
        "user": {
            "id": 1,
            "email": "user@example.com",
            "first_name": "John",
            "last_name": "Doe"
        }
    }
    """
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        # Validate credentials
        login_serializer = LoginSerializer(data=request.data)
        login_serializer.is_valid(raise_exception=True)
        user = login_serializer.validated_data["user"]

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                },
            },
            status=status.HTTP_200_OK,
        )


class TenantViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing tenants.
    
    Endpoints:
    - GET /tenants/ - List all tenants
    - POST /tenants/ - Create a new tenant
    - GET /tenants/{id}/ - Retrieve tenant details
    - PUT /tenants/{id}/ - Update tenant
    - DELETE /tenants/{id}/ - Delete tenant
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return TenantDetailSerializer
        return TenantSerializer
