#!/usr/bin/env python3
"""
Tenant-Scoped Authentication Test Script

This script demonstrates how to test the new tenant signup and login flow.

Usage: python test_tenant_auth.py
"""

import requests
import json
import sys

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api"

# Color codes for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
END = '\033[0m'


def print_header(text):
    print(f"\n{BLUE}{'=' * 60}")
    print(f"{text}")
    print(f"{'=' * 60}{END}\n")


def print_success(text):
    print(f"{GREEN}✓ {text}{END}")


def print_error(text):
    print(f"{RED}✗ {text}{END}")


def print_info(text):
    print(f"{YELLOW}ℹ {text}{END}")


def print_json(data, title="Response:"):
    print(f"{BLUE}{title}{END}")
    print(json.dumps(data, indent=2))


def test_tenant_signup():
    """Test creating a new tenant account"""
    print_header("TEST 1: Tenant Signup")
    
    signup_data = {
        "name": "Test Company",
        "email": "admin@testcompany.com",
        "password": "TestPassword123!",
        "password2": "TestPassword123!",
        "domain_url": "testcompany.example.com",
        "schema_name": "testcompany",
        "description": "Test tenant for testing",
    }
    
    print_info("Creating new tenant account...")
    try:
        response = requests.post(
            f"{API_BASE}/auth/tenant-signup/",
            json=signup_data,
            timeout=10
        )
        
        if response.status_code == 201:
            data = response.json()
            print_success(f"Tenant created: {data['name']} (ID: {data['id']})")
            print_success(f"Domain: {data['domain_url']}")
            print_success(f"Schema: {data['schema_name']}")
            print_json(data, "Signup Response:")
            return data
        else:
            print_error(f"Signup failed with status {response.status_code}")
            print_json(response.json(), "Error Response:")
            return None
            
    except requests.exceptions.RequestException as e:
        print_error(f"Request failed: {e}")
        return None


def test_tenant_login(tenant_domain, email, password):
    """Test tenant login"""
    print_header("TEST 2: Tenant Login")
    
    login_data = {
        "email": email,
        "password": password,
    }
    
    print_info(f"Logging in to tenant at {tenant_domain}...")
    try:
        # Construct tenant-specific URL
        tenant_url = f"http://{tenant_domain}:8000"
        login_url = f"{tenant_url}/api/auth/tenant-login/"
        
        print_info(f"Using login URL: {login_url}")
        
        response = requests.post(
            login_url,
            json=login_data,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Login successful!")
            print_success(f"Tenant: {data['tenant']['name']}")
            print_success(f"Access token received")
            print_json(data, "Login Response:")
            return data
        else:
            print_error(f"Login failed with status {response.status_code}")
            print_json(response.json(), "Error Response:")
            return None
            
    except requests.exceptions.RequestException as e:
        print_error(f"Request failed: {e}")
        print_info("Note: Make sure the tenant domain is configured in /etc/hosts")
        print_info("  127.0.0.1 testcompany.example.com")
        return None


def test_token_refresh(refresh_token):
    """Test refreshing access token"""
    print_header("TEST 3: Token Refresh")
    
    refresh_data = {
        "refresh": refresh_token,
    }
    
    print_info("Refreshing access token...")
    try:
        response = requests.post(
            f"{API_BASE}/auth/token/refresh/",
            json=refresh_data,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Token refreshed successfully!")
            print_json(data, "Refresh Response:")
            return data
        else:
            print_error(f"Token refresh failed with status {response.status_code}")
            print_json(response.json(), "Error Response:")
            return None
            
    except requests.exceptions.RequestException as e:
        print_error(f"Request failed: {e}")
        return None


def test_whatsapp_integration(tenant_domain, access_token):
    """Test WhatsApp integration endpoints"""
    print_header("TEST 4: WhatsApp Integration (Tenant-Scoped)")
    
    print_info("Fetching WhatsApp accounts for tenant...")
    try:
        tenant_url = f"http://{tenant_domain}:8000"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        
        response = requests.get(
            f"{tenant_url}/api/integrations/whatsapp-accounts/",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"WhatsApp accounts retrieved")
            print_json(data, "WhatsApp Accounts Response:")
            return data
        else:
            print_error(f"Failed to fetch WhatsApp accounts: {response.status_code}")
            print_json(response.json(), "Error Response:")
            return None
            
    except requests.exceptions.RequestException as e:
        print_error(f"Request failed: {e}")
        return None


def test_multiple_tenants():
    """Test creating and managing multiple tenants"""
    print_header("TEST 5: Multiple Tenants (Multi-Tenancy)")
    
    tenants_data = [
        {
            "name": "Acme Corp",
            "email": "admin@acme.com",
            "password": "AcmePass123!",
            "password2": "AcmePass123!",
            "domain_url": "acme.example.com",
            "schema_name": "acme",
        },
        {
            "name": "TechCorp",
            "email": "admin@techcorp.com",
            "password": "TechPass123!",
            "password2": "TechPass123!",
            "domain_url": "techcorp.example.com",
            "schema_name": "techcorp",
        },
    ]
    
    tenants = []
    for tenant_data in tenants_data:
        print_info(f"Creating tenant: {tenant_data['name']}...")
        try:
            response = requests.post(
                f"{API_BASE}/auth/tenant-signup/",
                json=tenant_data,
                timeout=10
            )
            
            if response.status_code == 201:
                tenant = response.json()
                tenants.append(tenant)
                print_success(f"✓ {tenant['name']} created")
            else:
                print_error(f"✗ Failed to create {tenant_data['name']}")
                
        except requests.exceptions.RequestException as e:
            print_error(f"Request failed: {e}")
    
    print_info(f"\nTotal tenants created: {len(tenants)}")
    for tenant in tenants:
        print_success(f"  - {tenant['name']} ({tenant['domain_url']})")


def main():
    """Run all tests"""
    print(f"{BLUE}{'=' * 60}")
    print("Tenant-Scoped Authentication Test Suite")
    print(f"{'=' * 60}{END}\n")
    
    print_info("Make sure:")
    print_info("  1. Django server is running on http://localhost:8000")
    print_info("  2. PostgreSQL database is configured")
    print_info("  3. For login tests, update /etc/hosts with tenant domains")
    
    # Test 1: Signup
    tenant = test_tenant_signup()
    if not tenant:
        print_error("Signup test failed. Exiting.")
        return
    
    # Test 2: Multiple tenants
    test_multiple_tenants()
    
    # Test 3: Login
    login_response = test_tenant_login(
        tenant["domain_url"],
        tenant["email"],
        "TestPassword123!"
    )
    
    if not login_response:
        print_error("Login test failed. Continuing with remaining tests...")
    else:
        # Test 4: Token refresh
        refresh_response = test_token_refresh(login_response["refresh"])
        
        # Test 5: WhatsApp integration
        if refresh_response:
            test_whatsapp_integration(
                tenant["domain_url"],
                refresh_response["access"]
            )
    
    # Summary
    print_header("Test Summary")
    print_success("All tests completed!")
    print_info("Check the responses above for any errors.")
    print_info("\nNext steps:")
    print_info("  1. Configure your frontend to use the new endpoints")
    print_info("  2. Update /etc/hosts with your tenant domains for testing")
    print_info("  3. Run migrations: python manage.py migrate_schemas")
    print_info("  4. Start the worker: python whatsapp_worker.py")


if __name__ == "__main__":
    main()
