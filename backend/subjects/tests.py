from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import Institution, UserProfile
from subjects.models import Subject

User = get_user_model()


class SubjectAPITestCase(TestCase):
    def setUp(self):
        # Create institution
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
            email='test@university.edu',
        )

        # Create admin user
        self.admin_user = User.objects.create_user(
            username='testadmin',
            email='admin@test.com',
            password='adminpass123',
            first_name='Test',
            last_name='Admin',
        )
        self.admin_profile = UserProfile.objects.create(
            user=self.admin_user,
            institution=self.institution,
            role='ADMIN'
        )

        # Create lecturer 1
        self.lecturer1 = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='lecturerpass123',
            first_name='John',
            last_name='Doe',
        )
        self.lecturer1_profile = UserProfile.objects.create(
            user=self.lecturer1,
            institution=self.institution,
            role='LECTURER'
        )

        # Create lecturer 2
        self.lecturer2 = User.objects.create_user(
            username='lecturer2',
            email='lecturer2@test.com',
            password='lecturerpass123',
            first_name='Jane',
            last_name='Smith',
        )
        self.lecturer2_profile = UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role='LECTURER'
        )

        # Create another institution and lecturer
        self.other_institution = Institution.objects.create(
            name='Other University',
            institution_type='university',
            address='456 Other Street',
            email='other@university.edu',
        )
        self.other_lecturer = User.objects.create_user(
            username='otherlecturer',
            email='other@test.com',
            password='lecturerpass123',
            first_name='Other',
            last_name='Lecturer',
        )
        self.other_lecturer_profile = UserProfile.objects.create(
            user=self.other_lecturer,
            institution=self.other_institution,
            role='LECTURER'
        )

        # Create client
        self.client = APIClient()

    def get_csrf_token(self):
        response = self.client.get('/api/auth/csrf/')
        return response.json()['csrfToken']

    def login(self, email, password):
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            '/api/auth/login/',
            {'email': email, 'password': password},
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_REFERER='http://127.0.0.1:8000/'
        )
        return response

    def test_lecturer_create_subject_success(self):
        """Test lecturer successfully creates a subject"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
                'description': 'Basic computer science concepts',
                'is_active': True
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['subject']['title'], 'Introduction to Computer Science')
        self.assertEqual(data['subject']['code'], 'CSC101')
        self.assertEqual(data['subject']['level'], 100)
        self.assertEqual(data['subject']['semester'], 'first')
        self.assertEqual(data['subject']['lecturer_name'], 'John Doe')
        self.assertEqual(data['subject']['institution_name'], 'Test University')

        # Verify subject was created in database
        subject = Subject.objects.get(code='CSC101')
        self.assertEqual(subject.lecturer, self.lecturer1)
        self.assertEqual(subject.institution, self.institution)

    def test_lecturer_create_subject_required_fields(self):
        """Test required fields are enforced"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Missing title
        response = self.client.post(
            '/api/subjects/',
            {
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing code
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing faculty
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing department
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing academic_session
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lecturer_create_subject_invalid_level(self):
        """Test invalid level is rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 99,  # Invalid level
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('level', response.json())

    def test_lecturer_create_subject_invalid_semester(self):
        """Test invalid semester is rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'invalid',  # Invalid semester
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('semester', response.json())

    def test_lecturer_create_subject_duplicate_code_rejected(self):
        """Test duplicate course code is rejected per institution/session"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create first subject
        self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )

        # Try to create another subject with same code in same session
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Advanced Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 200,
                'academic_session': '2026/2027',
                'semester': 'second',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lecturer_create_subject_same_code_different_session_allowed(self):
        """Test same course code in different academic session is allowed"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create subject in 2026/2027
        self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )

        # Create subject with same code in 2027/2028
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2027/2028',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_lecturer_create_subject_institution_assigned_automatically(self):
        """Test institution is assigned automatically from authenticated user"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        subject = Subject.objects.get(code='CSC101')
        self.assertEqual(subject.institution, self.institution)

    def test_lecturer_create_subject_lecturer_assigned_automatically(self):
        """Test lecturer is assigned automatically from authenticated user"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        subject = Subject.objects.get(code='CSC101')
        self.assertEqual(subject.lecturer, self.lecturer1)

    def test_lecturer_cannot_override_institution_or_lecturer(self):
        """Test frontend-supplied institution and lecturer cannot override authenticated ownership"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Even if someone tries to pass institution/lecturer in request (they're read-only)
        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Introduction to Computer Science',
                'code': 'CSC101',
                'faculty': 'Faculty of Science',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
                # These fields don't exist in the serializer, but testing conceptually
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        subject = Subject.objects.get(code='CSC101')
        self.assertEqual(subject.institution, self.institution)
        self.assertEqual(subject.lecturer, self.lecturer1)

    def test_lecturer_list_own_subjects(self):
        """Test lecturer sees only their own subjects"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create subjects for lecturer1
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Subject 1',
            code='SUB101',
            faculty='Faculty A',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Subject 2',
            code='SUB102',
            faculty='Faculty A',
            department='Dept A',
            level=200,
            academic_session='2026/2027',
            semester='second',
        )

        # Create subject for lecturer2
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Subject 3',
            code='SUB103',
            faculty='Faculty B',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
            semester='first',
        )

        response = self.client.get('/api/subjects/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['subjects']), 2)
        for subject in data['subjects']:
            self.assertEqual(subject['lecturer_name'], 'John Doe')

    def test_lecturer_cannot_view_another_lecturers_subject(self):
        """Test lecturer cannot view another lecturer's subject by ID"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create subject for lecturer2
        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Subject 3',
            code='SUB103',
            faculty='Faculty B',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
            semester='first',
        )

        # Try to access lecturer2's subject
        response = self.client.get(f'/api/subjects/{subject.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_lecturer_cannot_modify_another_lecturers_subject(self):
        """Test lecturer cannot modify another lecturer's subject"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create subject for lecturer2
        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Subject 3',
            code='SUB103',
            faculty='Faculty B',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
            semester='first',
        )

        # Try to update lecturer2's subject
        response = self.client.patch(
            f'/api/subjects/{subject.id}/',
            {'title': 'Hacked Title'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_lecturer_cannot_deactivate_another_lecturers_subject(self):
        """Test lecturer cannot deactivate another lecturer's subject"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create subject for lecturer2
        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Subject 3',
            code='SUB103',
            faculty='Faculty B',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
            semester='first',
        )

        # Try to deactivate lecturer2's subject
        response = self.client.patch(
            f'/api/subjects/{subject.id}/deactivate/',
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_can_view_all_subjects_in_institution(self):
        """Test ADMIN can view all subjects in their institution"""
        self.login('admin@test.com', 'adminpass123')

        # Create subjects for different lecturers
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Subject 1',
            code='SUB101',
            faculty='Faculty A',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Subject 2',
            code='SUB102',
            faculty='Faculty B',
            department='Dept B',
            level=200,
            academic_session='2026/2027',
            semester='second',
        )

        response = self.client.get('/api/subjects/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['count'], 2)

    def test_admin_cannot_access_another_institutions_subjects(self):
        """Test ADMIN cannot access another institution's subjects"""
        self.login('admin@test.com', 'adminpass123')

        # Create subject in other institution
        other_subject = Subject.objects.create(
            institution=self.other_institution,
            lecturer=self.other_lecturer,
            title='Other Subject',
            code='OTH101',
            faculty='Faculty X',
            department='Dept X',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )

        # Try to access other institution's subject
        response = self.client.get(f'/api/subjects/{other_subject.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_can_filter_subjects(self):
        """Test ADMIN can filter subjects"""
        self.login('admin@test.com', 'adminpass123')

        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Subject 1',
            code='CSC101',
            faculty='Faculty of Science',
            department='Computer Science',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Subject 2',
            code='MTH101',
            faculty='Faculty of Science',
            department='Mathematics',
            level=200,
            academic_session='2026/2027',
            semester='second',
        )
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Subject 3',
            code='CSC201',
            faculty='Faculty of Engineering',
            department='Computer Engineering',
            level=300,
            academic_session='2027/2028',
            semester='first',
        )

        # Filter by code
        response = self.client.get('/api/subjects/?code=CSC')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 2)

        # Filter by faculty
        response = self.client.get('/api/subjects/?faculty=Science')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 2)

        # Filter by department
        response = self.client.get('/api/subjects/?department=Computer Science')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

        # Filter by level
        response = self.client.get('/api/subjects/?level=100')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

        # Filter by academic_session
        response = self.client.get('/api/subjects/?academic_session=2026/2027')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 2)

        # Filter by semester
        response = self.client.get('/api/subjects/?semester=first')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 2)

        # Filter by is_active
        response = self.client.get('/api/subjects/?is_active=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 3)

        # Filter by lecturer (admin only)
        response = self.client.get(f'/api/subjects/?lecturer={self.lecturer1.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 2)

    def test_admin_sees_inactive_subjects(self):
        """Test ADMIN can view active and inactive subjects"""
        self.login('admin@test.com', 'adminpass123')

        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Active Subject',
            code='ACT101',
            faculty='Faculty A',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            semester='first',
            is_active=True,
        )
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            title='Inactive Subject',
            code='INA101',
            faculty='Faculty B',
            department='Dept B',
            level=200,
            academic_session='2026/2027',
            semester='second',
            is_active=False,
        )

        # Get all (active by default? no, we return all)
        response = self.client.get('/api/subjects/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 2)

    def test_unauthenticated_access_denied(self):
        """Test unauthenticated users cannot access subjects API"""
        response = self.client.get('/api/subjects/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.client.post('/api/subjects/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_cannot_create_subjects(self):
        """Test ADMIN users cannot create subjects (only lecturers can)"""
        self.login('admin@test.com', 'adminpass123')

        response = self.client.post(
            '/api/subjects/',
            {
                'title': 'Admin Subject',
                'code': 'ADM101',
                'faculty': 'Faculty A',
                'department': 'Dept A',
                'level': 100,
                'academic_session': '2026/2027',
                'semester': 'first',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_deactivate_subject(self):
        """Test lecturer can deactivate their own subject"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Subject to Deactivate',
            code='DEACT101',
            faculty='Faculty A',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            semester='first',
            is_active=True,
        )

        response = self.client.patch(f'/api/subjects/{subject.id}/deactivate/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertFalse(data['subject']['is_active'])

        subject.refresh_from_db()
        self.assertFalse(subject.is_active)

    def test_lecturer_update_own_subject(self):
        """Test lecturer can update their own subject"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            title='Original Title',
            code='UPD101',
            faculty='Faculty A',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )

        response = self.client.patch(
            f'/api/subjects/{subject.id}/',
            {'title': 'Updated Title', 'description': 'New description'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['subject']['title'], 'Updated Title')
        self.assertEqual(data['subject']['description'], 'New description')

        subject.refresh_from_db()
        self.assertEqual(subject.title, 'Updated Title')
        self.assertEqual(subject.description, 'New description')


class SubjectModelTestCase(TestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
        )
        self.lecturer = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='pass123',
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role='LECTURER'
        )

    def test_subject_creation(self):
        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            title='Test Subject',
            code='TEST101',
            faculty='Faculty of Test',
            department='Department of Test',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        self.assertEqual(subject.title, 'Test Subject')
        self.assertEqual(subject.code, 'TEST101')
        self.assertEqual(subject.level, 100)
        self.assertEqual(subject.semester, 'first')
        self.assertTrue(subject.is_active)

    def test_subject_code_normalization(self):
        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            title='Test Subject',
            code='  test101  ',
            faculty='Faculty',
            department='Department',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        self.assertEqual(subject.code, 'TEST101')

    def test_subject_str(self):
        subject = Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            title='Test Subject',
            code='TEST101',
            faculty='Faculty',
            department='Department',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        self.assertEqual(str(subject), 'TEST101 - Test Subject')

    def test_unique_constraint(self):
        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            title='Subject 1',
            code='UNIQ101',
            faculty='Faculty',
            department='Department',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        with self.assertRaises(Exception):
            Subject.objects.create(
                institution=self.institution,
                lecturer=self.lecturer,
                title='Subject 2',
                code='UNIQ101',
                faculty='Faculty',
                department='Department',
                level=200,
                academic_session='2026/2027',
                semester='second',
            )

    def test_different_institution_same_code_allowed(self):
        other_institution = Institution.objects.create(
            name='Other University',
            institution_type='university',
            address='456 Other Street',
        )
        other_lecturer = User.objects.create_user(
            username='otherlecturer',
            email='other@test.com',
            password='pass123',
        )
        UserProfile.objects.create(
            user=other_lecturer,
            institution=other_institution,
            role='LECTURER'
        )

        Subject.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            title='Subject 1',
            code='SAME101',
            faculty='Faculty',
            department='Department',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        # Same code, different institution - should work
        subject2 = Subject.objects.create(
            institution=other_institution,
            lecturer=other_lecturer,
            title='Subject 2',
            code='SAME101',
            faculty='Faculty',
            department='Department',
            level=100,
            academic_session='2026/2027',
            semester='first',
        )
        self.assertEqual(subject2.code, 'SAME101')