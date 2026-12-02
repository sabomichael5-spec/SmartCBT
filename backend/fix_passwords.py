import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password

User = get_user_model()

# Update admin user
u = User.objects.get(email='admin@test.com')
u.password = make_password('adminpass123')
u.save()
print(f"Updated admin: {u.email}, password hash: {u.password[:50]}...")

# Update lecturer2
u = User.objects.get(email='lecturer2@test.com')
u.password = make_password('lecturerpass123')
u.save()
print(f"Updated lecturer2: {u.email}, password hash: {u.password[:50]}...")

# Update inactive
u = User.objects.get(email='inactive@test.com')
u.password = make_password('inactivepass123')
u.save()
print(f"Updated inactive: {u.email}, password hash: {u.password[:50]}...")

# Update noprofile
u = User.objects.get(email='noprofile@test.com')
u.password = make_password('noprofilepass123')
u.save()
print(f"Updated noprofile: {u.email}, password hash: {u.password[:50]}...")

# Verify all
for email in ['admin@test.com', 'lecturer2@test.com', 'inactive@test.com', 'noprofile@test.com']:
    u = User.objects.get(email=email)
    print(f"{email}: check_password='adminpass123' -> {u.check_password('adminpass123')}")
    print(f"{email}: check_password='lecturerpass123' -> {u.check_password('lecturerpass123')}")
    print(f"{email}: check_password='inactivepass123' -> {u.check_password('inactivepass123')}")
    print(f"{email}: check_password='noprofilepass123' -> {u.check_password('noprofilepass123')}")