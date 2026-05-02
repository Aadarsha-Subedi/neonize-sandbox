"""
URL configuration for config project.

Path-based tenant routing:
- /api/auth/tenant-signup/ - Public endpoint for tenant creation
- /api/auth/tenant-login/ - Public endpoint for tenant login
- /api/<schema_name>/ - Tenant-scoped endpoints (e.g., /api/mycompany/)
- /api/<schema_name>/integrations/whatsapp-accounts/ - Tenant-scoped API resources
"""
from django.contrib import admin
from django.urls import path, include, re_path

urlpatterns = [
    path('admin/', admin.site.urls),
    # Public authentication endpoints (no schema required)
    path('api/', include('tenants.urls')),
    # Tenant-scoped endpoints with schema name in path
    re_path(r'^api/(?P<schema_name>[a-zA-Z0-9_-]+)/', include([
        path('integrations/', include('integrations.urls')),
        path('auth/', include('tenants.tenant_urls')),
    ])),
]
