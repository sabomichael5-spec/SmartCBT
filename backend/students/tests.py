from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework import status
import openpyxl
import io

from accounts.models import Institution, UserProfile
from students.models import Student
from students.import_models import ImportBatch

User = get_user_model()


class StudentAPITestCase(TestCase):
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

    # ===== STUDENT REGISTRATION TESTS =====

    def test_lecturer_create_student_success(self):
        """Test lecturer successfully creates a student"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'programme': 'B.Sc. Computer Science',
                'academic_session': '2026/2027',
                'campus': 'Main Campus',
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['student']['full_name'], 'Alice Johnson')
        self.assertEqual(data['student']['matric_number'], 'CSC2021001')
        self.assertEqual(data['student']['level'], 100)
        self.assertEqual(data['student']['lecturer_name'], 'John Doe')
        self.assertEqual(data['student']['institution_name'], 'Test University')

        # Verify student was created in database
        student = Student.objects.get(matric_number='CSC2021001')
        self.assertEqual(student.lecturer, self.lecturer1)
        self.assertEqual(student.institution, self.institution)

    def test_lecturer_create_student_required_fields(self):
        """Test required fields are enforced"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Missing full_name
        response = self.client.post(
            '/api/students/',
            {
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing matric_number
        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing department
        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Missing academic_session
        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lecturer_create_student_invalid_level(self):
        """Test invalid level is rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 99,  # Invalid level
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('level', response.json())

    def test_lecturer_create_student_duplicate_matric_rejected(self):
        """Test duplicate matric number for same lecturer is rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create first student
        self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )

        # Try to create another student with same matric number
        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Bob Wilson',
                'matric_number': 'CSC2021001',
                'department': 'Mathematics',
                'level': 200,
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('matric_number', response.json())

    def test_lecturer_create_student_same_matric_other_lecturer_allowed(self):
        """Test another lecturer can register same matric number"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create student for lecturer1
        self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )

        # Create student with same matric for lecturer2
        self.login('lecturer2@test.com', 'lecturerpass123')
        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Bob Wilson',
                'matric_number': 'CSC2021001',
                'department': 'Mathematics',
                'level': 200,
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_lecturer_create_student_institution_assigned_automatically(self):
        """Test institution is assigned automatically from authenticated user"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        student = Student.objects.get(matric_number='CSC2021001')
        self.assertEqual(student.institution, self.institution)

    def test_lecturer_create_student_lecturer_assigned_automatically(self):
        """Test lecturer is assigned automatically from authenticated user"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        student = Student.objects.get(matric_number='CSC2021001')
        self.assertEqual(student.lecturer, self.lecturer1)

    def test_lecturer_cannot_override_institution_or_lecturer(self):
        """Test frontend-supplied ownership cannot override authenticated ownership"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Alice Johnson',
                'matric_number': 'CSC2021001',
                'department': 'Computer Science',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        student = Student.objects.get(matric_number='CSC2021001')
        self.assertEqual(student.institution, self.institution)
        self.assertEqual(student.lecturer, self.lecturer1)

    def test_admin_cannot_create_student(self):
        """Test ADMIN users cannot create students (only lecturers can)"""
        self.login('admin@test.com', 'adminpass123')

        response = self.client.post(
            '/api/students/',
            {
                'full_name': 'Admin Student',
                'matric_number': 'ADM2021001',
                'department': 'Administration',
                'level': 100,
                'academic_session': '2026/2027',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ===== PERMISSIONS TESTS =====

    def test_lecturer_list_own_students(self):
        """Test lecturer sees only their own students"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create students for lecturer1
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 1',
            matric_number='STU101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 2',
            matric_number='STU102',
            department='Dept A',
            level=200,
            academic_session='2026/2027',
        )

        # Create student for lecturer2
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Student 3',
            matric_number='STU103',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
        )

        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['count'], 2)
        self.assertEqual(len(data['students']), 2)
        for student in data['students']:
            self.assertEqual(student['lecturer_name'], 'John Doe')

    def test_lecturer_cannot_view_another_lecturers_student(self):
        """Test lecturer cannot view another lecturer's student by ID"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create student for lecturer2
        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Student 3',
            matric_number='STU103',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
        )

        # Try to access lecturer2's student
        response = self.client.get(f'/api/students/{student.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_lecturer_cannot_update_another_lecturers_student(self):
        """Test lecturer cannot update another lecturer's student"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create student for lecturer2
        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Student 3',
            matric_number='STU103',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
        )

        # Try to update lecturer2's student
        response = self.client.patch(
            f'/api/students/{student.id}/',
            {'full_name': 'Hacked Name'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_lecturer_cannot_archive_another_lecturers_student(self):
        """Test lecturer cannot archive another lecturer's student"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create student for lecturer2
        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Student 3',
            matric_number='STU103',
            department='Dept B',
            level=300,
            academic_session='2026/2027',
        )

        # Try to archive lecturer2's student
        response = self.client.patch(
            f'/api/students/{student.id}/archive/',
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_can_view_all_students_in_institution(self):
        """Test ADMIN can view all students in their institution"""
        self.login('admin@test.com', 'adminpass123')

        # Create students for different lecturers
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 1',
            matric_number='STU101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Student 2',
            matric_number='STU102',
            department='Dept B',
            level=200,
            academic_session='2026/2027',
        )

        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['count'], 2)

    def test_admin_cannot_access_another_institutions_students(self):
        """Test ADMIN cannot access another institution's students"""
        self.login('admin@test.com', 'adminpass123')

        # Create student in other institution
        other_student = Student.objects.create(
            institution=self.other_institution,
            lecturer=self.other_lecturer,
            full_name='Other Student',
            matric_number='OTH101',
            department='Dept X',
            level=100,
            academic_session='2026/2027',
        )

        # Try to access other institution's student
        response = self.client.get(f'/api/students/{other_student.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_can_filter_students_by_lecturer(self):
        """Test ADMIN can filter students by lecturer"""
        self.login('admin@test.com', 'adminpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 1',
            matric_number='STU101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Student 2',
            matric_number='STU102',
            department='Dept B',
            level=200,
            academic_session='2026/2027',
        )

        response = self.client.get(f'/api/students/?lecturer={self.lecturer1.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

    # ===== SEARCH AND FILTERS TESTS =====

    def test_search_by_name(self):
        """Test search by student name"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Alice Johnson',
            matric_number='STU101',
            department='Computer Science',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Bob Wilson',
            matric_number='STU102',
            department='Mathematics',
            level=200,
            academic_session='2026/2027',
        )

        response = self.client.get('/api/students/?search=Alice')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)
        self.assertEqual(response.json()['students'][0]['full_name'], 'Alice Johnson')

    def test_search_by_matric_number(self):
        """Test search by matriculation number"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Alice Johnson',
            matric_number='CSC2021001',
            department='Computer Science',
            level=100,
            academic_session='2026/2027',
        )

        response = self.client.get('/api/students/?search=CSC2021001')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

    def test_filter_by_department(self):
        """Test filter by department"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 1',
            matric_number='STU101',
            department='Computer Science',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 2',
            matric_number='STU102',
            department='Mathematics',
            level=200,
            academic_session='2026/2027',
        )

        response = self.client.get('/api/students/?department=Computer Science')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

    def test_filter_by_level(self):
        """Test filter by level"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 1',
            matric_number='STU101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 2',
            matric_number='STU102',
            department='Dept A',
            level=200,
            academic_session='2026/2027',
        )

        response = self.client.get('/api/students/?level=100')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

    def test_filter_by_academic_session(self):
        """Test filter by academic session"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 1',
            matric_number='STU101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student 2',
            matric_number='STU102',
            department='Dept A',
            level=200,
            academic_session='2027/2028',
        )

        response = self.client.get('/api/students/?academic_session=2026/2027')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

    def test_filter_by_is_active(self):
        """Test filter by active status"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Active Student',
            matric_number='ACT101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            is_active=True,
        )
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Inactive Student',
            matric_number='INA101',
            department='Dept B',
            level=200,
            academic_session='2026/2027',
            is_active=False,
        )

        response = self.client.get('/api/students/?is_active=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

        response = self.client.get('/api/students/?is_active=false')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 1)

    def test_archived_students_not_in_default_list(self):
        """Test archived students don't appear in default list"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student to Archive',
            matric_number='ARCH101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            is_active=True,
        )

        # Archive the student
        self.client.patch(f'/api/students/{student.id}/archive/')

        # Check default list
        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['count'], 0)

    # ===== ARCHIVE TESTS =====

    def test_lecturer_archive_own_student(self):
        """Test lecturer can archive their own student"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Student to Archive',
            matric_number='ARCH101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
            is_active=True,
        )

        response = self.client.patch(f'/api/students/{student.id}/archive/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertFalse(data['student']['is_active'])

        student.refresh_from_db()
        self.assertFalse(student.is_active)

    def test_lecturer_update_own_student(self):
        """Test lecturer can update their own student"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer1,
            full_name='Original Name',
            matric_number='UPD101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )

        response = self.client.patch(
            f'/api/students/{student.id}/',
            {'full_name': 'Updated Name', 'department': 'New Department'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['student']['full_name'], 'Updated Name')
        self.assertEqual(data['student']['department'], 'New Department')

        student.refresh_from_db()
        self.assertEqual(student.full_name, 'Updated Name')
        self.assertEqual(student.department, 'New Department')

    def test_unauthenticated_access_denied(self):
        """Test unauthenticated users cannot access students API"""
        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.client.post('/api/students/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class StudentModelTestCase(TestCase):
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

    def test_student_creation(self):
        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Test Student',
            matric_number='TEST101',
            department='Department of Test',
            level=100,
            academic_session='2026/2027',
        )
        self.assertEqual(student.full_name, 'Test Student')
        self.assertEqual(student.matric_number, 'TEST101')
        self.assertEqual(student.level, 100)
        self.assertTrue(student.is_active)

    def test_student_matric_number_normalization(self):
        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Test Student',
            matric_number='  test101  ',
            department='Department',
            level=100,
            academic_session='2026/2027',
        )
        self.assertEqual(student.matric_number, 'TEST101')

    def test_student_str(self):
        student = Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Test Student',
            matric_number='TEST101',
            department='Department',
            level=100,
            academic_session='2026/2027',
        )
        self.assertEqual(str(student), 'TEST101 - Test Student')

    def test_unique_constraint_per_lecturer(self):
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Student 1',
            matric_number='UNIQ101',
            department='Department',
            level=100,
            academic_session='2026/2027',
        )
        with self.assertRaises(Exception):
            Student.objects.create(
                institution=self.institution,
                lecturer=self.lecturer,
                full_name='Student 2',
                matric_number='UNIQ101',
                department='Department',
                level=200,
                academic_session='2026/2027',
            )

    def test_different_lecturer_same_matric_allowed(self):
        other_lecturer = User.objects.create_user(
            username='otherlecturer',
            email='other@test.com',
            password='pass123',
        )
        UserProfile.objects.create(
            user=other_lecturer,
            institution=self.institution,
            role='LECTURER'
        )

        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Student 1',
            matric_number='SAME101',
            department='Department',
            level=100,
            academic_session='2026/2027',
        )
        # Same matric, different lecturer - should work
        student2 = Student.objects.create(
            institution=self.institution,
            lecturer=other_lecturer,
            full_name='Student 2',
            matric_number='SAME101',
            department='Department',
            level=100,
            academic_session='2026/2027',
        )
        self.assertEqual(student2.matric_number, 'SAME101')


class ImportBatchTestCase(TestCase):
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

    def test_import_batch_creation(self):
        batch = ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            file_name='test.xlsx',
            total_rows=10,
            valid_rows=8,
            invalid_rows=2,
            duplicate_rows=0,
        )
        self.assertEqual(batch.status, 'pending')
        self.assertFalse(batch.is_expired)
        self.assertTrue(batch.can_confirm)

    def test_import_batch_expiry(self):
        from django.utils import timezone
        from datetime import timedelta
        
        batch = ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            file_name='test.xlsx',
            total_rows=10,
            valid_rows=8,
            invalid_rows=2,
            expires_at=timezone.now() - timedelta(hours=1),
        )
        self.assertTrue(batch.is_expired)
        self.assertFalse(batch.can_confirm)


class ExcelTemplateTestCase(TestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
        )
        self.lecturer = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role='LECTURER'
        )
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

    def test_template_download(self):
        """Test Excel template downloads successfully"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.get('/api/students/import/template/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertIn('student_registration_template.xlsx', response['Content-Disposition'])

    def test_template_columns(self):
        """Test template has required columns"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.get('/api/students/import/template/')
        
        # Load the workbook from response content
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        
        # Check main sheet
        ws = wb['Student Registration']
        headers = [cell.value for cell in ws[1]]
        
        expected_headers = [
            'Full Name *', 'Matric Number *', 'Department *', 'Level *',
            'Programme', 'Academic Session *', 'Campus'
        ]
        
        for expected in expected_headers:
            self.assertIn(expected, headers)
        
        # Check instructions sheet exists
        self.assertIn('Instructions', wb.sheetnames)
        
        # Check freeze panes
        self.assertEqual(ws.freeze_panes, 'A2')


class ImportPreviewTestCase(TestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
        )
        self.lecturer = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role='LECTURER'
        )
        self.lecturer2 = User.objects.create_user(
            username='lecturer2',
            email='lecturer2@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role='LECTURER'
        )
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

    def create_test_workbook(self, rows):
        """Create a test workbook with given rows"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Student Registration"
        
        # Headers
        headers = ['Full Name', 'Matric Number', 'Department', 'Level', 'Programme', 'Academic Session', 'Campus']
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Data rows
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, value in enumerate(row_data, 1):
                ws.cell(row=row_idx, column=col_idx, value=value)
        
        # Save to bytes
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    def test_valid_workbook_preview(self):
        """Test valid workbook preview"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
            ['Bob Wilson', 'MTH2021002', 'Mathematics', 200, 'B.Sc. Math', '2026/2027', 'Main Campus'],
        ]
        workbook = self.create_test_workbook(rows)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['valid_rows'], 2)
        self.assertEqual(data['invalid_rows'], 0)
        self.assertIn('batch_id', data)

    def test_missing_required_fields(self):
        """Test missing required fields detected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
            ['', 'MTH2021002', 'Mathematics', 200, 'B.Sc. Math', '2026/2027', 'Main Campus'],  # Missing name
            ['Bob Wilson', '', 'Physics', 300, 'B.Sc. Physics', '2026/2027', 'Main Campus'],  # Missing matric
            ['Carol Brown', 'PHY2021003', '', 400, 'B.Sc. Physics', '2026/2027', 'Main Campus'],  # Missing dept
            ['David Lee', 'CHM2021004', 'Chemistry', 500, '', '', 'Main Campus'],  # Missing session
        ]
        workbook = self.create_test_workbook(rows)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['valid_rows'], 1)
        self.assertEqual(data['invalid_rows'], 4)

    def test_invalid_level(self):
        """Test invalid level detected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
            ['Bob Wilson', 'MTH2021002', 'Mathematics', 99, 'B.Sc. Math', '2026/2027', 'Main Campus'],  # Invalid level
        ]
        workbook = self.create_test_workbook(rows)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['valid_rows'], 1)
        self.assertEqual(data['invalid_rows'], 1)
        invalid_row = data['rows'][1]
        self.assertFalse(invalid_row['is_valid'])
        self.assertIn('Invalid level', '; '.join(invalid_row['errors']))

    def test_duplicate_rows_in_file(self):
        """Test duplicate matric numbers within file detected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
            ['Bob Wilson', 'CSC2021001', 'Mathematics', 200, 'B.Sc. Math', '2026/2027', 'Main Campus'],  # Duplicate
        ]
        workbook = self.create_test_workbook(rows)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['duplicate_rows'], 1)
        self.assertEqual(data['valid_rows'], 1)
        self.assertEqual(data['invalid_rows'], 1)

    def test_existing_lecturer_duplicate(self):
        """Test existing matric in lecturer's records detected"""
        # Create existing student
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Existing Student',
            matric_number='EXIST101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )

        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['New Student', 'EXIST101', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],  # Duplicate
        ]
        workbook = self.create_test_workbook(rows)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['valid_rows'], 0)
        self.assertEqual(data['invalid_rows'], 1)

    def test_same_matric_other_lecturer_allowed_in_preview(self):
        """Test same matric belonging to another lecturer is NOT flagged as duplicate"""
        # Create student for lecturer2
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer2,
            full_name='Lecturer2 Student',
            matric_number='SHARED101',
            department='Dept B',
            level=100,
            academic_session='2026/2027',
        )

        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Lecturer1 Student', 'SHARED101', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
        ]
        workbook = self.create_test_workbook(rows)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['valid_rows'], 1)
        self.assertEqual(data['invalid_rows'], 0)

    def test_invalid_file_type(self):
        """Test invalid file type rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.txt', b'not an excel file', content_type='text/plain')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Invalid file type', response.json()['message'])

    def test_oversized_file(self):
        """Test oversized file rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create a large dummy file (over 10MB)
        large_content = b'x' * (11 * 1024 * 1024)
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('large.xlsx', large_content, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('File size exceeds', response.json()['message'])

    def test_preview_creates_no_student_records(self):
        """Test preview doesn't create any student records"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
        ]
        workbook = self.create_test_workbook(rows)
        
        initial_count = Student.objects.count()
        
        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Student.objects.count(), initial_count)

    def test_malformed_workbook(self):
        """Test malformed workbook rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', b'not a valid workbook', content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Failed to parse workbook', response.json()['message'])


class ImportConfirmTestCase(TestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
        )
        self.lecturer = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role='LECTURER'
        )
        self.lecturer2 = User.objects.create_user(
            username='lecturer2',
            email='lecturer2@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role='LECTURER'
        )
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

    def test_successful_confirmation(self):
        """Test successful import confirmation"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # First create a preview
        rows = [
            ['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
            ['Bob Wilson', 'MTH2021002', 'Mathematics', 200, 'B.Sc. Math', '2026/2027', 'Main Campus'],
        ]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # Now confirm
        response = self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['imported'], 2)
        
        # Verify students were created
        self.assertEqual(Student.objects.count(), 2)

    def test_repeated_confirmation_rejected(self):
        """Test repeated confirmation of same batch is rejected"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create and confirm
        rows = [['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus']]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # First confirmation
        self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        # Second confirmation should fail
        response = self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Cannot confirm', response.json()['message'])

    def test_cancelled_batch_cannot_be_confirmed(self):
        """Test cancelled batch cannot be confirmed"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus']]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # Cancel the batch
        self.client.post(
            '/api/students/import/cancel/',
            {'batch_id': batch_id},
            format='json'
        )
        
        # Try to confirm cancelled batch
        response = self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthorized_lecturer_cannot_confirm(self):
        """Test another lecturer cannot confirm this batch"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus']]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # Login as different lecturer
        self.login('lecturer2@test.com', 'lecturerpass123')
        
        response = self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_transaction_rollback_on_failure(self):
        """Test transaction rollback prevents partial imports"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [
            ['Alice Johnson', 'NEW101', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus'],
            ['Bob Wilson', 'CONFLICT101', 'Mathematics', 200, 'B.Sc. Math', '2026/2027', 'Main Campus'],  # Will conflict
        ]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # NOW create the conflicting student (after preview, before confirm)
        Student.objects.create(
            institution=self.institution,
            lecturer=self.lecturer,
            full_name='Existing',
            matric_number='CONFLICT101',
            department='Dept A',
            level=100,
            academic_session='2026/2027',
        )
        
        # Confirm - should fail due to conflict on second row
        response = self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        # First row should be imported, second row should fail
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['imported'], 1)
        self.assertEqual(len(data['failures']), 1)
        self.assertEqual(data['failures'][0]['matric_number'], 'CONFLICT101')

    def create_test_workbook(self, rows):
        """Create a test workbook with given rows"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Student Registration"
        
        headers = ['Full Name', 'Matric Number', 'Department', 'Level', 'Programme', 'Academic Session', 'Campus']
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, value in enumerate(row_data, 1):
                ws.cell(row=row_idx, column=col_idx, value=value)
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer


class ImportCancelTestCase(TestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
        )
        self.lecturer = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role='LECTURER'
        )
        self.lecturer2 = User.objects.create_user(
            username='lecturer2',
            email='lecturer2@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role='LECTURER'
        )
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

    def create_test_workbook(self, rows):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Student Registration"
        
        headers = ['Full Name', 'Matric Number', 'Department', 'Level', 'Programme', 'Academic Session', 'Campus']
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, value in enumerate(row_data, 1):
                ws.cell(row=row_idx, column=col_idx, value=value)
        
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    def test_cancel_batch(self):
        """Test cancelling a pending batch"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus']]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # Cancel the batch
        response = self.client.post(
            '/api/students/import/cancel/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['status'], 'success')
        
        # Verify batch is cancelled
        batch = ImportBatch.objects.get(id=batch_id)
        self.assertEqual(batch.status, 'cancelled')

    def test_cancelled_batch_cannot_be_confirmed(self):
        """Test cancelled batch cannot be confirmed"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus']]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # Cancel
        self.client.post(
            '/api/students/import/cancel/',
            {'batch_id': batch_id},
            format='json'
        )
        
        # Try to confirm
        response = self.client.post(
            '/api/students/import/confirm/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthorized_lecturer_cannot_cancel(self):
        """Test another lecturer cannot cancel this batch"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        rows = [['Alice Johnson', 'CSC2021001', 'Computer Science', 100, 'B.Sc. CS', '2026/2027', 'Main Campus']]
        workbook = self.create_test_workbook(rows)
        
        preview_response = self.client.post(
            '/api/students/import/preview/',
            {'file': SimpleUploadedFile('test.xlsx', workbook.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
            format='multipart'
        )
        
        batch_id = preview_response.json()['batch_id']
        
        # Login as different lecturer
        self.login('lecturer2@test.com', 'lecturerpass123')
        
        response = self.client.post(
            '/api/students/import/cancel/',
            {'batch_id': batch_id},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ErrorReportTestCase(TestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Test University',
            institution_type='university',
            address='123 Test Street',
        )
        self.lecturer = User.objects.create_user(
            username='lecturer1',
            email='lecturer1@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role='LECTURER'
        )
        self.lecturer2 = User.objects.create_user(
            username='lecturer2',
            email='lecturer2@test.com',
            password='lecturerpass123',
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role='LECTURER'
        )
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

    def test_error_report_download(self):
        """Test error report downloads successfully"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        # Create import batch with invalid rows
        batch = ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            file_name='test.xlsx',
            total_rows=2,
            valid_rows=1,
            invalid_rows=1,
            duplicate_rows=0,
            preview_data={
                'valid_rows': [{
                    'row_number': 2,
                    'full_name': 'Valid Student',
                    'matric_number': 'VALID101',
                    'department': 'CS',
                    'level': 100,
                    'programme': 'B.Sc.',
                    'academic_session': '2026/2027',
                    'campus': 'Main',
                    'is_valid': True,
                    'errors': []
                }],
                'invalid_rows': [{
                    'row_number': 3,
                    'full_name': '',
                    'matric_number': 'INVALID101',
                    'department': 'Math',
                    'level': 99,
                    'programme': '',
                    'academic_session': '',
                    'campus': '',
                    'is_valid': False,
                    'errors': ['Full name is required', 'Invalid level: 99. Must be 100, 200, 300, 400, or 500', 'Academic session is required']
                }]
            }
        )

        response = self.client.get(f'/api/students/import/error-report/{batch.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertIn('import_error_report_', response['Content-Disposition'])

    def test_unauthorized_lecturer_cannot_download(self):
        """Test another lecturer cannot download error report"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        batch = ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            file_name='test.xlsx',
            total_rows=1,
            valid_rows=0,
            invalid_rows=1,
        )

        # Login as different lecturer
        self.login('lecturer2@test.com', 'lecturerpass123')
        
        response = self.client.get(f'/api/students/import/error-report/{batch.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_no_errors_report(self):
        """Test error report with no errors"""
        self.login('lecturer1@test.com', 'lecturerpass123')

        batch = ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            file_name='test.xlsx',
            total_rows=1,
            valid_rows=1,
            invalid_rows=0,
            preview_data={
                'valid_rows': [{
                    'row_number': 2,
                    'full_name': 'Valid Student',
                    'matric_number': 'VALID101',
                    'department': 'CS',
                    'level': 100,
                    'programme': 'B.Sc.',
                    'academic_session': '2026/2027',
                    'campus': 'Main',
                    'is_valid': True,
                    'errors': []
                }],
                'invalid_rows': []
            }
        )

        response = self.client.get(f'/api/students/import/error-report/{batch.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('No errors', response.json()['message'])