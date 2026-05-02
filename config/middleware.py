"""
Custom middleware for path-based tenant routing.

Instead of domain-based routing, this middleware extracts the schema name
from the URL path (e.g., /api/mycompany/...) and sets the tenant context.
"""

from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse
from django.db import connection
from tenants.models import Tenant
import re


class PathBasedTenantMiddleware(MiddlewareMixin):
    """
    Middleware to extract tenant from URL path.
    
    Supports URLs like:
    - /api/<schema_name>/whatsapp-accounts/
    - /api/<schema_name>/auth/tenant-login/
    
    Also allows public endpoints without schema name:
    - /api/auth/tenant-signup/
    - /api/tenants/
    - /admin/
    """
    
    # Patterns that don't require a schema_name in the path
    PUBLIC_PATTERNS = [
        r'^/api/auth/tenant-signup/$',
        r'^/api/auth/tenant-login/$',
        r'^/api/tenants/$',
        r'^/api/tenants/\d+/$',
        r'^/admin/',
    ]
    
    # Public patterns that can be accessed without authentication
    def is_public_path(self, path):
        """Check if the path is a public endpoint that doesn't need tenant context."""
        for pattern in self.PUBLIC_PATTERNS:
            if re.match(pattern, path):
                return True
        return False
    
    def process_request(self, request):
        """Extract tenant from URL path and set the schema context."""
        path = request.path
        
        # Check if this is a public path
        if self.is_public_path(path):
            # Use public schema for public endpoints
            connection.set_schema_to_public()
            request.tenant = None
            return None
        
        # Try to extract schema_name from the path
        # Pattern: /api/<schema_name>/... or /api/auth/<schema_name>/...
        schema_match = re.match(r'^/api/([a-zA-Z0-9_-]+)(?:/|$)', path)
        
        if not schema_match:
            # Check if it's a nested auth endpoint with schema
            schema_match = re.match(r'^/api/auth/([a-zA-Z0-9_-]+)(?:/|$)', path)
        
        if schema_match:
            schema_name = schema_match.group(1)
            
            # Don't treat these as schema names
            if schema_name in ['auth', 'tenants', 'integrations']:
                connection.set_schema_to_public()
                request.tenant = None
                return None
            
            try:
                # Look up the tenant by schema name
                tenant = Tenant.objects.get(schema_name=schema_name)
                
                # Set the tenant on the request
                request.tenant = tenant
                
                # Set the database schema context for this request
                connection.set_schema(schema_name)
                
                return None
            
            except Tenant.DoesNotExist:
                # Tenant not found - return 404
                return JsonResponse(
                    {'error': f'Tenant with schema "{schema_name}" not found'},
                    status=404
                )
        
        # No schema found in path - use public schema
        connection.set_schema_to_public()
        request.tenant = None
        return None
