from django.test import Client
from django.contrib.auth.models import User
from accounts.models import Institution, UserProfile
import json

print("=" * 70)
print("TESTING EMAIL-BASED AUTHENTICATION APIS")
print("=" * 70)

client = Client()

# Setup: Create institution and admin user
institution = Institution.objects.create(
    name="Test University",
    institution_type="university",
    registration_number="REG-001",
    address="123 Test Street, Test City",
    email="test@university.edu",
    phone="+1234567890"
)

# Create admin user
admin_user = User.objects.create_user(
    username="admin",
    email="admin@test.com",
    password="adminpass123"
)
admin_profile = UserProfile.objects.create(
    user=admin_user,
    institution=institution,
    role="ADMIN"
)

# Create lecturer user
lecturer_user = User.objects.create_user(
    username="lecturer",
    email="lecturer@test.com",
    password="lecturerpass123"
)
lecturer_profile = UserProfile.objects.create(
    user=lecturer_user,
    institution=institution,
    role="LECTURER"
)

# Create inactive user
inactive_user = User.objects.create_user(
    username="inactive",
    email="inactive@test.com",
    password="inactivepass123",
    is_active=False
)
inactive_profile = UserProfile.objects.create(
    user=inactive_user,
    institution=institution,
    role="LECTURER"
)

# Create user without profile
noprofile_user = User.objects.create_user(
    username="noprofile",
    email="noprofile@test.com",
    password="noprofilepass123"
)

print(f"\nSetup complete:")
print(f"  Institution: {institution.name} (ID: {institution.id})")
print(f"  Admin: {admin_user.username} / {admin_user.email}")
print(f"  Lecturer: {lecturer_user.username} / {lecturer_user.email}")
print(f"  Inactive: {inactive_user.username} / {inactive_user.email}")
print(f"  NoProfile: {noprofile_user.username} / {noprofile_user.email}")

# ============================================================
# TEST 1: CSRF Token Endpoint
# ============================================================
print("\n" + "=" * 70)
print("TEST 1: CSRF Token Endpoint (GET /api/auth/csrf/)")
print("=" * 70)
response = client.get('/api/auth/csrf/')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
csrf_token = response.cookies.get('csrftoken')
print(f"CSRF Cookie: {csrf_token}")
if response.status_code == 200 and 'csrfToken' in response.json():
    print("✅ SUCCESS: CSRF token returned and cookie set")

# ============================================================
# TEST 2: ADMIN Login with Email/Password
# ============================================================
print("\n" + "=" * 70)
print("TEST 2: ADMIN Login (POST /api/auth/login/)")
print("=" * 70)
response = client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 200:
    data = response.json()
    if data['user']['role'] == 'ADMIN' and data['user']['institution'] == 'Test University':
        print("✅ SUCCESS: ADMIN login works, correct role and institution")

# ============================================================
# TEST 3: LECTURER Login with Email/Password
# ============================================================
print("\n" + "=" * 70)
print("TEST 3: LECTURER Login (POST /api/auth/login/)")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'lecturer@test.com',
    'password': 'lecturerpass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 200:
    data = response.json()
    if data['user']['role'] == 'LECTURER' and data['user']['institution'] == 'Test University':
        print("✅ SUCCESS: LECTURER login works, correct role and institution")

# ============================================================
# TEST 4: Valid Email with Incorrect Password
# ============================================================
print("\n" + "=" * 70)
print("TEST 4: Valid Email, Incorrect Password")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'wrongpassword'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Incorrect password rejected with generic error")

# ============================================================
# TEST 5: Unregistered Email
# ============================================================
print("\n" + "=" * 70)
print("TEST 5: Unregistered Email")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'nonexistent@test.com',
    'password': 'anypassword'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Unregistered email rejected with generic error (no enumeration)")

# ============================================================
# TEST 6: Inactive Account
# ============================================================
print("\n" + "=" * 70)
print("TEST 6: Inactive Account")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'inactive@test.com',
    'password': 'inactivepass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Inactive account rejected")

# ============================================================
# TEST 7: Account Without UserProfile
# ============================================================
print("\n" + "=" * 70)
print("TEST 7: Account Without UserProfile")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'noprofile@test.com',
    'password': 'noprofilepass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Account without profile rejected")

# ============================================================
# TEST 8: Case-Insensitive Email Login
# ============================================================
print("\n" + "=" * 70)
print("TEST 8: Case-Insensitive Email Login")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'ADMIN@TEST.COM',  # Different case
    'password': 'adminpass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 200:
    print("✅ SUCCESS: Case-insensitive email login works")

# ============================================================
# TEST 9: Missing Email
# ============================================================
print("\n" + "=" * 70)
print("TEST 9: Missing Email")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'password': 'adminpass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Missing email rejected")

# ============================================================
# TEST 10: Missing Password
# ============================================================
print("\n" + "=" * 70)
print("TEST 10: Missing Password")
print("=" * 70)
client.logout()
response = client.post('/api/auth/login/', {
    'email': 'admin@test.com'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Missing password rejected")

# ============================================================
# TEST 11: Login Without CSRF Token (Should Fail)
# ============================================================
print("\n" + "=" * 70)
print("TEST 11: Login Without CSRF Token")
print("=" * 70)
# Create new client without CSRF token
from django.test import Client
client_no_csrf = Client(enforce_csrf_checks=True)
response = client_no_csrf.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2) if response.status_code != 403 else '403 Forbidden'}")
if response.status_code == 403:
    print("✅ SUCCESS: Login without CSRF token rejected")

# ============================================================
# TEST 12: Login With Invalid CSRF Token (Should Fail)
# ============================================================
print("\n" + "=" * 70)
print("TEST 12: Login With Invalid CSRF Token")
print("=" * 70)
response = client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN='invalid-token')
print(f"Status: {response.status_code}")
if response.status_code == 403:
    print("✅ SUCCESS: Login with invalid CSRF token rejected")
else:
    print(f"Response: {json.dumps(response.json(), indent=2)}")

# ============================================================
# TEST 13: Login With Valid CSRF Token (Should Succeed)
# ============================================================
print("\n" + "=" * 70)
print("TEST 13: Login With Valid CSRF Token")
print("=" * 70)
client.logout()
# Get CSRF token first
response = client.get('/api/auth/csrf/')
csrf_token = response.cookies.get('csrftoken')
response = client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
print(f"Status: {response.status_code}")
if response.status_code == 200:
    print("✅ SUCCESS: Login with valid CSRF token works")

# ============================================================
# TEST 14: Current User Endpoint (Authenticated)
# ============================================================
print("\n" + "=" * 70)
print("TEST 14: Current User Endpoint - ADMIN")
print("=" * 70)
response = client.get('/api/auth/me/')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 200:
    data = response.json()
    if data['user']['role'] == 'ADMIN' and data['user']['institution'] == 'Test University':
        print("✅ SUCCESS: Current user endpoint returns correct ADMIN info")

# ============================================================
# TEST 15: Current User Endpoint - LECTURER
# ============================================================
print("\n" + "=" * 70)
print("TEST 15: Current User Endpoint - LECTURER")
print("=" * 70)
client.logout()
client.post('/api/auth/login/', {
    'email': 'lecturer@test.com',
    'password': 'lecturerpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
response = client.get('/api/auth/me/')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 200:
    data = response.json()
    if data['user']['role'] == 'LECTURER' and data['user']['institution'] == 'Test University':
        print("✅ SUCCESS: Current user endpoint returns correct LECTURER info")

# ============================================================
# TEST 16: Current User Endpoint - Unauthenticated
# ============================================================
print("\n" + "=" * 70)
print("TEST 16: Current User Endpoint - Unauthenticated")
print("=" * 70)
client.logout()
response = client.get('/api/auth/me/')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 403:
    print("✅ SUCCESS: Unauthenticated access to /me/ rejected")

# ============================================================
# TEST 17: Logout Endpoint
# ============================================================
print("\n" + "=" * 70)
print("TEST 17: Logout Endpoint")
print("=" * 70)
# Login first
client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')

# Verify authenticated
response = client.get('/api/auth/me/')
print(f"Pre-logout auth check: {response.status_code}")

# Logout
response = client.post('/api/auth/logout/', content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
print(f"Logout status: {response.status_code}")
print(f"Logout response: {json.dumps(response.json(), indent=2)}")

# Verify unauthenticated
response = client.get('/api/auth/me/')
print(f"Post-logout auth check: {response.status_code}")
if response.status_code == 403:
    print("✅ SUCCESS: Logout destroys session, subsequent requests rejected")

# ============================================================
# TEST 18: Logout Without CSRF Token (Should Fail)
# ============================================================
print("\n" + "=" * 70)
print("TEST 18: Logout Without CSRF Token")
print("=" * 70)
client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
# Try logout without CSRF
client_no_csrf = Client(enforce_csrf_checks=True)
# Need to copy session
client_no_csrf.cookies = client.cookies
response = client_no_csrf.post('/api/auth/logout/', content_type='application/json')
print(f"Status: {response.status_code}")
if response.status_code == 403:
    print("✅ SUCCESS: Logout without CSRF token rejected")

# ============================================================
# TEST 19: Session Key Changes During Login (Session Fixation Prevention)
# ============================================================
print("\n" + "=" * 70)
print("TEST 19: Session Key Cycles During Login")
print("=" * 70)
client.logout()
# Get initial session key
client.get('/api/auth/csrf/')
initial_session = client.session.session_key
print(f"Initial session key: {initial_session}")

# Login
response = client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
new_session = client.session.session_key
print(f"Post-login session key: {new_session}")
if initial_session != new_session:
    print("✅ SUCCESS: Session key cycled during login (session fixation prevention)")

# ============================================================
# TEST 20: Health Endpoint Still Works
# ============================================================
print("\n" + "=" * 70)
print("TEST 20: Health Endpoint (Public)")
print("=" * 70)
client.logout()
response = client.get('/api/health/')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 200:
    print("✅ SUCCESS: Health endpoint still works without authentication")

# ============================================================
# TEST 21: Lecturer Creation Still Works (ADMIN)
# ============================================================
print("\n" + "=" * 70)
print("TEST 21: Lecturer Creation (ADMIN)")
print("=" * 70)
client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
response = client.post('/api/auth/lecturers/', {
    'full_name': 'Dr. New Lecturer',
    'username': 'newlecturer',
    'email': 'newlecturer@test.com',
    'password': 'StrongPass123!',
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 201:
    print("✅ SUCCESS: Lecturer creation still works")

# ============================================================
# TEST 22: Lecturer Cannot Create Another Lecturer
# ============================================================
print("\n" + "=" * 70)
print("TEST 22: Lecturer Cannot Create Another Lecturer")
print("=" * 70)
client.logout()
client.post('/api/auth/login/', {
    'email': 'lecturer@test.com',
    'password': 'lecturerpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
response = client.post('/api/auth/lecturers/', {
    'full_name': 'Dr. Unauthorized',
    'username': 'unauthorized',
    'email': 'unauthorized@test.com',
    'password': 'StrongPass123!',
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 403:
    print("✅ SUCCESS: LECTURER cannot create lecturers")

# ============================================================
# TEST 23: Email Uniqueness Enforced
# ============================================================
print("\n" + "=" * 70)
print("TEST 23: Email Uniqueness Enforced")
print("=" * 70)
client.logout()
client.post('/api/auth/login/', {
    'email': 'admin@test.com',
    'password': 'adminpass123'
}, content_type='application/json', HTTP_X_CSRFTOKEN=csrf_token.value if csrf_token else '')
response = client.post('/api/auth/lecturers/', {
    'full_name': 'Dr. Duplicate Email',
    'username': 'dupemail',
    'email': 'lecturer@test.com',  # Already exists
    'password': 'StrongPass123!',
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Duplicate email rejected")

# ============================================================
# TEST 24: Username Uniqueness Enforced
# ============================================================
print("\n" + "=" * 70)
print("TEST 24: Username Uniqueness Enforced")
print("=" * 70)
response = client.post('/api/auth/lecturers/', {
    'full_name': 'Dr. Duplicate Username',
    'username': 'lecturer',  # Already exists
    'email': 'different@test.com',
    'password': 'StrongPass123!',
}, content_type='application/json')
print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
if response.status_code == 400:
    print("✅ SUCCESS: Duplicate username rejected")

# ============================================================
# TEST 25: Institution Isolation - Admin Cannot Create for Other Institution
# ============================================================
print("\n" + "=" * 70)
print("TEST 25: Institution Isolation")
print("=" * 70)
# Create another institution
institution2 = Institution.objects.create(
    name="Other University",
    institution_type="university",
    registration_number="REG-002",
    address="456 Other Street",
    email="other@university.edu",
    phone="+0987654321"
)
# Admin from institution 1 tries to create lecturer for institution 2 via frontend input
response = client.post('/api/auth/lecturers/', {
    'full_name': 'Dr. Cross Institution',
    'username': 'crossinst',
    'email': 'crossinst@test.com',
    'password': 'StrongPass123!',
    'institution': institution2.id,  # Should be ignored
}, content_type='application/json')
print(f"Status: {response.status_code}")
if response.status_code == 201:
    data = response.json()
    if data['lecturer']['institution_id'] == institution.id:
        print("✅ SUCCESS: Lecturer assigned to admin's institution (not frontend input)")
    else:
        print("❌ FAIL: Institution override attempted")

# Summary
print("\n" + "=" * 70)
print("ALL TESTS COMPLETED")
print("=" * 70)

client.logout()