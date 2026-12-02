#!/usr/bin/env python3
"""
End-to-end test of the frontend authentication flow.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"
FRONTEND_URL = "http://localhost:5173"

session = requests.Session()

def print_test(name, success, details=""):
    status = "PASS" if success else "FAIL"
    print(f"[{status}] {name}")
    if details:
        print(f"  {details}")

def test_csrf_token():
    response = session.get(f"{BASE_URL}/auth/csrf/")
    if response.status_code == 200:
        data = response.json()
        csrf_token = data.get('csrfToken')
        if csrf_token:
            print_test("CSRF Token Endpoint", True, f"Token: {csrf_token[:20]}...")
            return csrf_token
    print_test("CSRF Token Endpoint", False, f"Status: {response.status_code}")
    return None

def test_login(email, password, csrf_token, should_succeed=True):
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': email, 'password': password},
                           headers=headers)
    success = (response.status_code == 200) == should_succeed
    print_test(f"Login ({email})", success, f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"  User: {data.get('user', {}).get('username')} ({data.get('user', {}).get('role')})")
        return data.get('user')
    return None

def test_me():
    response = session.get(f"{BASE_URL}/auth/me/")
    success = response.status_code == 200
    print_test("Current User (/me/)", success, f"Status: {response.status_code}")
    if success:
        data = response.json()
        print(f"  User: {data.get('user', {}).get('username')} ({data.get('user', {}).get('role')})")
        return data.get('user')
    return None

def test_logout(csrf_token):
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    response = session.post(f"{BASE_URL}/auth/logout/", json={}, headers=headers)
    success = response.status_code == 200
    print_test("Logout", success, f"Status: {response.status_code}")
    return success

def test_session_persistence():
    """Test that session persists across requests (simulating page refresh)"""
    # First, check if we have a valid session
    user = test_me()
    if user:
        print_test("Session Persistence (simulated refresh)", True, f"User: {user.get('username')}")
        return True
    else:
        print_test("Session Persistence (simulated refresh)", False, "No valid session")
        return False

def test_role_redirects():
    """Test that admin and lecturer get different dashboards"""
    # We already tested admin login above
    # Let's test lecturer
    global session
    session = requests.Session()  # New session for lecturer
    
    csrf_token = test_csrf_token()
    if not csrf_token:
        return False
    
    user = test_login('lecturer2@test.com', 'lecturerpass123', csrf_token, True)
    if not user:
        return False
    
    if user.get('role') == 'LECTURER':
        print_test("Lecturer Role Detection", True, f"Role: {user.get('role')}")
        return True
    else:
        print_test("Lecturer Role Detection", False, f"Expected LECTURER, got {user.get('role')}")
        return False

def test_invalid_credentials():
    global session
    session = requests.Session()
    
    csrf_token = test_csrf_token()
    if not csrf_token:
        return False
    
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    
    # Wrong password
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'admin@test.com', 'password': 'wrongpass'},
                           headers=headers)
    success1 = response.status_code == 400
    print_test("Invalid Credentials (wrong password)", success1, f"Status: {response.status_code}")
    
    # Non-existent email
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'nonexistent@test.com', 'password': 'anypass'},
                           headers=headers)
    success2 = response.status_code == 400
    print_test("Invalid Credentials (nonexistent email)", success2, f"Status: {response.status_code}")
    
    # Missing email
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'password': 'adminpass123'},
                           headers=headers)
    success3 = response.status_code == 400
    print_test("Missing Email", success3, f"Status: {response.status_code}")
    
    # Missing password
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'admin@test.com'},
                           headers=headers)
    success4 = response.status_code == 400
    print_test("Missing Password", success4, f"Status: {response.status_code}")
    
    return success1 and success2 and success3 and success4

def test_csrf_protection():
    """Test CSRF protection"""
    global session
    session = requests.Session()
    
    # Login without CSRF token
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'admin@test.com', 'password': 'adminpass123'},
                           headers={'Content-Type': 'application/json'})
    success1 = response.status_code == 403
    print_test("CSRF Protection (no token)", success1, f"Status: {response.status_code}")
    
    # Login with invalid CSRF token
    csrf_token = test_csrf_token()
    if csrf_token:
        headers = {
            'Content-Type': 'application/json',
            'X-CSRFToken': 'invalid-token',
            'Referer': 'http://127.0.0.1:8000/'
        }
        response = session.post(f"{BASE_URL}/auth/login/", 
                               json={'email': 'admin@test.com', 'password': 'adminpass123'},
                               headers=headers)
        success2 = response.status_code == 403
        print_test("CSRF Protection (invalid token)", success2, f"Status: {response.status_code}")
        return success1 and success2
    
    return success1

def test_case_insensitive_email():
    global session
    session = requests.Session()
    
    csrf_token = test_csrf_token()
    if not csrf_token:
        return False
    
    headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf_token,
        'Referer': 'http://127.0.0.1:8000/'
    }
    
    response = session.post(f"{BASE_URL}/auth/login/", 
                           json={'email': 'ADMIN@TEST.COM', 'password': 'adminpass123'},
                           headers=headers)
    success = response.status_code == 200
    print_test("Case-Insensitive Email", success, f"Status: {response.status_code}")
    return success

def test_frontend_accessible():
    """Test that frontend is accessible"""
    try:
        response = requests.get(FRONTEND_URL, timeout=5)
        success = response.status_code == 200
        print_test("Frontend Accessible", success, f"Status: {response.status_code}")
        return success
    except Exception as e:
        print_test("Frontend Accessible", False, f"Error: {e}")
        return False

def main():
    print("=" * 60)
    print("SMARTCBT FRONTEND AUTHENTICATION TESTS")
    print("=" * 60)
    
    all_passed = True
    
    print("\n--- Frontend ---")
    all_passed &= test_frontend_accessible()
    
    print("\n--- Backend API ---")
    csrf_token = test_csrf_token()
    all_passed &= csrf_token is not None
    
    print("\n--- Admin Login ---")
    user = test_login('admin@test.com', 'adminpass123', csrf_token, True)
    all_passed &= user is not None
    
    print("\n--- Current User (Admin) ---")
    all_passed &= test_me() is not None
    
    print("\n--- Session Persistence ---")
    all_passed &= test_session_persistence()
    
    print("\n--- Logout ---")
    csrf_token = test_csrf_token()  # New CSRF token after login
    all_passed &= test_logout(csrf_token)
    
    print("\n--- Invalid Credentials ---")
    all_passed &= test_invalid_credentials()
    
    print("\n--- CSRF Protection ---")
    all_passed &= test_csrf_protection()
    
    print("\n--- Case-Insensitive Email ---")
    all_passed &= test_case_insensitive_email()
    
    print("\n--- Lecturer Login ---")
    all_passed &= test_role_redirects()
    
    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED")
    else:
        print("SOME TESTS FAILED")
    print("=" * 60)

if __name__ == "__main__":
    main()