"""
Utilities for Neonize Worker integration with Django settings.

This module provides helper functions for the Neonize WhatsApp client (Go engine)
to access connection strings and configuration from environment variables.
"""

import os
from typing import Optional


def get_database_url() -> str:
    """
    Get the PostgreSQL DSN (Data Source Name) for Neonize Worker.
    
    The Neonize library (Go engine) requires a raw DSN string to connect to
    the database directly, as it cannot access Django's ORM or settings.
    
    Returns:
        str: PostgreSQL DSN in format: postgresql://user:password@host:port/database
        
    Raises:
        ValueError: If DATABASE_URL is not set in environment.
        
    Example:
        >>> from config.utils import get_database_url
        >>> dsn = get_database_url()
        >>> print(dsn)
        postgresql://neonize:neonize@localhost:5432/neonize
    """
    dsn = os.environ.get('DATABASE_URL')
    if not dsn:
        raise ValueError(
            'DATABASE_URL environment variable is not set. '
            'Please configure it in your .env file.'
        )
    return dsn


def get_database_credentials() -> dict:
    """
    Parse the DATABASE_URL and return individual connection components.
    
    This is useful if you need individual database credentials instead of
    the full DSN string.
    
    Returns:
        dict: Dictionary containing 'host', 'port', 'user', 'password', 'database'
        
    Example:
        >>> from config.utils import get_database_credentials
        >>> creds = get_database_credentials()
        >>> print(creds['host'])
        localhost
    """
    from urllib.parse import urlparse
    
    dsn = get_database_url()
    parsed = urlparse(dsn)
    
    return {
        'host': parsed.hostname or 'localhost',
        'port': parsed.port or 5432,
        'user': parsed.username,
        'password': parsed.password,
        'database': parsed.path.lstrip('/'),
    }


def get_neonize_session_name(tenant_schema_name: str) -> str:
    """
    Generate a Neonize session identifier from tenant schema name.
    
    Args:
        tenant_schema_name: The Django tenant schema name (e.g., 'tenant_1')
        
    Returns:
        str: Session name suitable for Neonize (e.g., 'tenant_1_whatsapp_session')
    """
    return f"{tenant_schema_name}_whatsapp_session"
