#!/usr/bin/env python3
"""
Authentication Test Script

This script demonstrates how to use the signup and token endpoints
with the Django backend API.

Usage: python test_auth.py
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


def test_signup():
    """Test the signup endpoint"""
    print_header("TEST 1: SIGNUP NEW USER")
    
    url = f"{API_BASE}/auth/signup/"
    payload = {
        "email": "testuser@example.com",
        "password": "TestPassword@123",
        "password2": "TestPassword@123",
        "first_name": "Test",
        "last_name": "User"
    }
    
    print_info(f"Endpoint: POST {url}")
    print_info(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code == 201:
            print_success("User signup successful (201 Created)")
            data = response.json()
            print_json(data)
            
            return {
                'access': data['access'],
                'refresh': data['refresh'],
                'user': data['user']
            }
        else:
            print_error(f"Signup failed with status {response.status_code}")
            print_json(response.json())
            return None
            
    except Exception as e:
        print_error(f"Exception during signup: {str(e)}")
        return None


def test_signup_duplicate():
    """Test signup with duplicate email"""
    print_header("TEST 2: SIGNUP WITH DUPLICATE EMAIL")
    
    url = f"{API_BASE}/auth/signup/"
    payload = {
        "email": "testuser@example.com",  # Same email as previous test
        "password": "DifferentPassword@123",
        "password2": "DifferentPassword@123",
        "first_name": "Another",
        "last_name": "User"
    }
    
    print_info(f"Endpoint: POST {url}")
    print_info("Attempting to signup with already registered email...")
    
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code == 400:
            print_success("Correctly rejected duplicate email (400 Bad Request)")
            print_json(response.json())
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print_json(response.json())
            
    except Exception as e:
        print_error(f"Exception: {str(e)}")


def test_signup_password_mismatch():
    """Test signup with mismatched passwords"""
    print_header("TEST 3: SIGNUP WITH MISMATCHED PASSWORDS")
    
    url = f"{API_BASE}/auth/signup/"
    payload = {
        "email": "another@example.com",
        "password": "Password@123",
        "password2": "DifferentPassword@123",  # Password mismatch
        "first_name": "Test",
        "last_name": "User"
    }
    
    print_info(f"Endpoint: POST {url}")
    print_info("Attempting to signup with mismatched passwords...")
    
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code == 400:
            print_success("Correctly rejected mismatched passwords (400 Bad Request)")
            print_json(response.json())
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print_json(response.json())
            
    except Exception as e:
        print_error(f"Exception: {str(e)}")


def test_access_protected_endpoint(access_token):
    """Test accessing a protected endpoint with the access token"""
    print_header("TEST 4: ACCESS PROTECTED ENDPOINT WITH TOKEN")
    
    url = f"{API_BASE}/tenants/"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    print_info(f"Endpoint: GET {url}")
    print_info(f"Authorization: Bearer {access_token[:20]}...")
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            print_success("Successfully accessed protected endpoint (200 OK)")
            print_json(response.json())
        else:
            print_error(f"Failed with status {response.status_code}")
            print_json(response.json())
            
    except Exception as e:
        print_error(f"Exception: {str(e)}")


def test_unauthorized_access():
    """Test accessing protected endpoint without token"""
    print_header("TEST 5: ACCESS WITHOUT TOKEN (UNAUTHORIZED)")
    
    url = f"{API_BASE}/tenants/"
    
    print_info(f"Endpoint: GET {url}")
    print_info("No authorization header provided...")
    
    try:
        response = requests.get(url)
        
        if response.status_code == 401:
            print_success("Correctly rejected unauthorized access (401 Unauthorized)")
            print_json(response.json())
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print_json(response.json())
            
    except Exception as e:
        print_error(f"Exception: {str(e)}")


def test_invalid_token():
    """Test accessing with invalid token"""
    print_header("TEST 6: ACCESS WITH INVALID TOKEN")
    
    url = f"{API_BASE}/tenants/"
    headers = {
        "Authorization": "Bearer invalid.token.here",
        "Content-Type": "application/json"
    }
    
    print_info(f"Endpoint: GET {url}")
    print_info("Using invalid token...")
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 401:
            print_success("Correctly rejected invalid token (401 Unauthorized)")
            print_json(response.json())
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print_json(response.json())
            
    except Exception as e:
        print_error(f"Exception: {str(e)}")


def test_refresh_token(refresh_token):
    """Test refreshing an access token"""
    print_header("TEST 7: REFRESH ACCESS TOKEN")
    
    url = f"{API_BASE}/auth/token/refresh/"
    payload = {"refresh": refresh_token}
    
    print_info(f"Endpoint: POST {url}")
    print_info(f"Refresh token: {refresh_token[:20]}...")
    
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code == 200:
            print_success("Successfully refreshed token (200 OK)")
            data = response.json()
            print_json(data)
            return data['access']
        else:
            print_error(f"Token refresh failed with status {response.status_code}")
            print_json(response.json())
            return None
            
    except Exception as e:
        print_error(f"Exception: {str(e)}")
        return None


def main():
    """Run all authentication tests"""
    print(f"\n{BLUE}{'*' * 60}")
    print("Django Backend - Authentication Tests")
    print(f"{'*' * 60}{END}\n")
    
    print_info(f"Base URL: {BASE_URL}")
    print_info(f"API Base: {API_BASE}")
    
    # Test 1: Signup
    tokens = test_signup()
    if not tokens:
        print_error("Signup test failed. Exiting.")
        sys.exit(1)
    
    # Test 2: Duplicate signup
    test_signup_duplicate()
    
    # Test 3: Password mismatch
    test_signup_password_mismatch()
    
    # Test 4: Access protected endpoint with token
    test_access_protected_endpoint(tokens['access'])
    
    # Test 5: Unauthorized access
    test_unauthorized_access()
    
    # Test 6: Invalid token
    test_invalid_token()
    
    # Test 7: Refresh token
    new_access_token = test_refresh_token(tokens['refresh'])
    
    if new_access_token:
        # Test with new token
        print_header("TEST 8: ACCESS WITH REFRESHED TOKEN")
        test_access_protected_endpoint(new_access_token)
    
    # Summary
    print_header("TEST SUMMARY")
    print_success("All authentication tests completed!")
    print_info("For more details, see: docs/AUTHENTICATION.md")
    print()


if __name__ == "__main__":
    main()
