#!/usr/bin/env python3
"""
Test authentication endpoints using requests library.
This simulates the frontend behavior more accurately.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"

session = requests.Session()

def print_test(name, success, details=""):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {name}")
    if details:
        print(f"  {details}")

def test_csrf_token():
    """Test CSRF token endpoint"""
    global session
    response = session.get(f"{BASE_URL}/auth/csrf/")
    if response.status_code == 200:
        data = response.json()
        csrf_token = data.get('csrfToken')
        csrf_cookie = session.cookies.get('csrftoken')
        if csrf_token and csrf_cookie:
            print_test("CSRF Token Endpoint", True, f"Token: {csrf_token[:20]}..., Cookie set")
            return csrf_token
    print_test("CSRF Token Endpoint", False, f"Status: {response.status_code}")
    return None

def test_login(email, password, csrf_token, should_succeed=True, test_name=""):
    """Test login with email/password"""
    global session
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': email, 'password': password},
                           headers=headers)
    success = (response.status_code == 200) == should_succeed
    print_test(test_name or f"Login ({email})", success, 
               f"Status: {response.status_code}, Response: {response.json()}")
    if response.status_code == 200:
        data = response.json()
        print(f"  User: {data.get('user', {}).get('username')} ({data.get('user', {}).get('role')})")
    return success

def test_me(csrf_token, should_succeed=True, test_name=""):
    """Test current user endpoint"""
    global session
    headers = {
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    response = session.get(f"{BASE_URL}/auth/me/", headers=headers)
    success = (response.status_code == 200) == should_succeed
    print_test(test_name or "Current User (/me/)", success,
               f"Status: {response.status_code}, Response: {response.json()}")
    return success

def test_logout(csrf_token, should_succeed=True, test_name=""):
    """Test logout endpoint"""
    global session
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    response = session.post(f"{BASE_URL}/auth/logout/", json={}, headers=headers)
    success = (response.status_code == 200) == should_succeed
    print_test(test_name or "Logout", success,
               f"Status: {response.status_code}, Response: {response.json()}")
    return success

def test_health():
    """Test health endpoint"""
    response = session.get(f"{BASE_URL}/health/")
    success = response.status_code == 200
    print_test("Health Endpoint", success, f"Status: {response.status_code}")
    return success

def test_lecturer_create(csrf_token, email, should_succeed=True, test_name=""):
    """Test lecturer creation"""
    global session
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    response = session.post(f"{BASE_URL}/auth/lecturers/",
                           json={
                               'full_name': 'Dr. Test Lecturer',
                               'username': f'testlecturer_{email.split("@")[0]}',
                               'email': email,
                               'password': 'StrongPass123!',
                           },
                           headers=headers)
    success = (response.status_code == 201) == should_succeed
    print_test(test_name or f"Lecturer Create ({email})", success,
               f"Status: {response.status_code}, Response: {response.json()}")
    return success

def main():
    print("=" * 60)
    print("SMARTCBT AUTHENTICATION API TESTS")
    print("=" * 60)
    
    # Test 1: Health endpoint
    print("\n--- Health Check ---")
    test_health()
    
    # Test 2: CSRF Token
    print("\n--- CSRF Token ---")
    csrf_token = test_csrf_token()
    if not csrf_token:
        print("Cannot continue without CSRF token")
        return
    
    # Test 3: Admin Login
    print("\n--- Admin Login ---")
    test_login('admin@test.com', 'adminpass123', csrf_token, True, "Admin Login")
    
    # Test 4: Current User (Admin)
    print("\n--- Current User (Admin) ---")
    test_me(csrf_token, True, "Admin /me/")
    
    # Test 5: Lecturer Login
    print("\n--- Lecturer Login ---")
    test_logout(csrf_token, True, "Logout before lecturer login")
    csrf_token = test_csrf_token()  # Get new CSRF token after logout
    test_login('lecturer2@test.com', 'lecturerpass123', csrf_token, True, "Lecturer Login")
    
    # Test 6: Current User (Lecturer)
    print("\n--- Current User (Lecturer) ---")
    test_me(csrf_token, True, "Lecturer /me/")
    
    # Test 7: Invalid Credentials
    print("\n--- Invalid Credentials ---")
    test_logout(csrf_token, True, "Logout")
    csrf_token = test_csrf_token()
    test_login('admin@test.com', 'wrongpassword', csrf_token, False, "Wrong Password")
    test_login('nonexistent@test.com', 'anypassword', csrf_token, False, "Unregistered Email")
    test_login('inactive@test.com', 'inactivepass123', csrf_token, False, "Inactive Account")
    
    # Test 8: Missing Fields
    print("\n--- Missing Fields ---")
    csrf_token = test_csrf_token()
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'password': 'adminpass123'},
                           headers={'Content-Type': 'application/json', 'X-CSRFToken': csrf_token})
    print_test("Missing Email", response.status_code == 400, f"Status: {response.status_code}")
    
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'admin@test.com'},
                           headers={'Content-Type': 'application/json', 'X-CSRFToken': csrf_token})
    print_test("Missing Password", response.status_code == 400, f"Status: {response.status_code}")
    
    # Test 9: Case-Insensitive Email
    print("\n--- Case-Insensitive Email ---")
    test_logout(csrf_token, True, "Logout")
    csrf_token = test_csrf_token()
    test_login('ADMIN@TEST.COM', 'adminpass123', csrf_token, True, "Case-Insensitive Email")
    
    # Test 10: CSRF Protection
    print("\n--- CSRF Protection ---")
    test_logout(csrf_token, True, "Logout")
    # Login without CSRF token
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'admin@test.com', 'password': 'adminpass123'},
                           headers={'Content-Type': 'application/json'})
    print_test("Login Without CSRF", response.status_code == 403, f"Status: {response.status_code}")
    
    # Login with invalid CSRF token
    csrf_token = test_csrf_token()
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'admin@test.com', 'password': 'adminpass123'},
                           headers={'Content-Type': 'application/json', 'X-CSRFToken': 'invalid-token'})
    print_test("Login With Invalid CSRF", response.status_code == 403, f"Status: {response.status_code}")
    
    # Login with valid CSRF token
    test_logout(csrf_token, True, "Logout")
    csrf_token = test_csrf_token()
    test_login('admin@test.com', 'adminpass123', csrf_token, True, "Login With Valid CSRF")
    
    # Test 11: Session Persistence
    print("\n--- Session Persistence ---")
    test_me(csrf_token, True, "Session Valid After Login")
    test_logout(csrf_token, True, "Logout")
    test_me(csrf_token, False, "Session Invalid After Logout")
    
    # Test 12: Lecturer Creation (Admin only)
    print("\n--- Lecturer Creation ---")
    test_logout(csrf_token, True, "Logout")
    csrf_token = test_csrf_token()
    test_login('admin@test.com', 'adminpass123', csrf_token, True, "Admin Login")
    test_lecturer_create(csrf_token, 'newlecturer1@test.com', True, "Create Lecturer")
    
    # Test 13: Lecturer Cannot Create
    print("\n--- Lecturer Cannot Create ---")
    test_logout(csrf_token, True, "Logout")
    csrf_token = test_csrf_token()
    test_login('lecturer2@test.com', 'lecturerpass123', csrf_token, True, "Lecturer Login")
    test_lecturer_create(csrf_token, 'newlecturer2@test.com', False, "Lecturer Create (Should Fail)")
    
    # Test 14: Email Uniqueness
    print("\n--- Email Uniqueness ---")
    test_logout(csrf_token, True, "Logout")
    csrf_token = test_csrf_token()
    test_login('admin@test.com', 'adminpass123', csrf_token, True, "Admin Login")
    test_lecturer_create(csrf_token, 'newlecturer1@test.com', True, "First Lecturer")
    test_lecturer_create(csrf_token, 'newlecturer1@test.com', False, "Duplicate Email (Should Fail)")
    
    # Test 15: Username Uniqueness
    print("\n--- Username Uniqueness ---")
    test_lecturer_create(csrf_token, 'different@test.com', True, "Second Lecturer")
    # Try to create with same username
    response = session.post(f"{BASE_URL}/auth/lecturers/",
                           json={
                               'full_name': 'Dr. Duplicate',
                               'username': f'testlecturer_newlecturer1',  # Same as first
                               'email': 'another@test.com',
                               'password': 'StrongPass123!',
                           },
                           headers={'Content-Type': 'application/json', 'X-CSRFToken': csrf_token, 'Referer': 'http://127.0.0.1:8000/'})
    print_test("Duplicate Username", response.status_code == 400, f"Status: {response.status_code}")
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    main()