"""
Custom JWT authentication for tenant-based (no-user) model.

Since each tenant is a single user (stored in Tenant model), 
we don't have Django users in tenant schemas. This authentication 
class validates JWT tokens that contain tenant_id instead of user_id.
"""

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken
from rest_framework.authentication import BaseAuthentication
from django.contrib.auth.models import User, AnonymousUser
from tenants.models import Tenant


class TenantUser:
    """
    A simple user-like object for tenant authentication.
    This allows IsAuthenticated permission to work without a Django User.
    """
    def __init__(self, tenant):
        self.tenant = tenant
        self.id = tenant.id
        self.username = tenant.email
        self.email = tenant.email
        self.is_authenticated = True
        self.is_active = True
    
    def __str__(self):
        return self.email


class TenantJWTAuthentication(BaseAuthentication):
    """
    Custom JWT authentication for tenant-based applications.
    
    Validates JWT tokens and sets request.tenant based on tenant_id claim.
    Unlike standard JWT auth, this doesn't require a Django user.
    """
    
    def authenticate(self, request):
        """
        Authenticate using JWT token with tenant_id claim.
        
        Token should contain:
        - tenant_id: ID of the tenant
        - schema_name: PostgreSQL schema name
        - email: Tenant email
        """
        # Try to get the JWT from the Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION', '').split()
        
        if len(auth_header) != 2 or auth_header[0].lower() != 'bearer':
            return None  # No token provided, let other auth methods handle it
        
        token_str = auth_header[1]
        
        # Use the default JWT authentication to decode the token
        jwt_auth = JWTAuthentication()
        try:
            # Validate and decode the token
            validated_token = jwt_auth.get_validated_token(token_str)
        except InvalidToken as e:
            raise AuthenticationFailed(str(e))
        except Exception as e:
            raise AuthenticationFailed(f'Token validation failed: {str(e)}')
        
        # Extract tenant_id from the token claims
        tenant_id = validated_token.get('tenant_id')
        if not tenant_id:
            raise AuthenticationFailed('Token missing tenant_id claim')
        
        try:
            # Get the tenant
            tenant = Tenant.objects.get(id=tenant_id)
        except Tenant.DoesNotExist:
            raise AuthenticationFailed(f'Tenant with id {tenant_id} not found')
        
        # Set tenant on request for use in views
        request.tenant = tenant
        
        # Return a tuple of (user, auth) - we use a TenantUser to satisfy IsAuthenticated
        # The tenant is available via request.tenant
        user = TenantUser(tenant)
        return (user, validated_token)
    
    def authenticate_header(self, request):
        """Return the string used in WWW-Authenticate header."""
        return 'Bearer'
