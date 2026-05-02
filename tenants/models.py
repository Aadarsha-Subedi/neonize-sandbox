from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from tenant_schemas.models import TenantMixin


class Tenant(TenantMixin):
    """
    Tenant model for multi-tenancy support with single-user per tenant.
    
    Inherits from TenantMixin which provides schema_name and domain_url.
    Each tenant has exactly one user account with email/password credentials.
    """
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    
    # Single user credentials per tenant
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # auto_create_schema will be set to True by default
    auto_create_schema = True

    def set_password(self, password: str):
        """Hash and set the password"""
        self.password_hash = make_password(password)
    
    def check_password(self, password: str) -> bool:
        """Verify password against hash"""
        return check_password(password, self.password_hash)

    def __str__(self):
        return f"{self.name} ({self.email})"
