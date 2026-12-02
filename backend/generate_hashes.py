from django.contrib.auth.hashers import make_password

print(make_password('adminpass123'))
print(make_password('lecturerpass123'))
print(make_password('inactivepass123'))
print(make_password('noprofilepass123'))