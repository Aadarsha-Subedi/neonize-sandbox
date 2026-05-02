"""
Tenant-scoped URL endpoints.

These URLs are accessed via /api/<schema_name>/auth/ paths.
For example: /api/mycompany/auth/tenant-login/
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import TenantLoginView


urlpatterns = [
    # Tenant-scoped login endpoint
    path('tenant-login/', TenantLoginView.as_view(), name='tenant-login'),
    # Token refresh can also be tenant-scoped
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
]
