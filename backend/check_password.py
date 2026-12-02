from django.contrib.auth import get_user_model
User = get_user_model()
u = User.objects.get(email='admin@test.com')
print(f'User: {u.username}')
print(f'Password: {u.password[:50]}...')
print(f'Check: {u.check_password("adminpass123")}')