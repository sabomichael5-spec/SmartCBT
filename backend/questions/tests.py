import json
from io import BytesIO
from datetime import timedelta
from decimal import Decimal
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import Institution, UserProfile
from subjects.models import Subject
from students.models import Student
from questions.models import Question
from questions.import_models import ImportBatch
from questions.parser import QuestionParser, ParsedQuestion, ParseResult

User = get_user_model()


class QuestionParserTestCase(TestCase):
    """Test the TXT question parser"""

    def setUp(self):
        self.parser = QuestionParser()

    def test_parse_valid_mcq(self):
        """Test parsing a valid MCQ question"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
C. Central Program Utility
D. Control Processing Unit
ANSWER: A
MARK: 2
TOPIC: Computer Architecture
DIFFICULTY: EASY"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 0)

        q = result.questions[0]
        self.assertEqual(q.question_text, "What does CPU stand for?")
        self.assertEqual(q.question_type, "MCQ")
        self.assertEqual(len(q.options), 4)
        self.assertEqual(q.correct_answers, ["A"])
        self.assertEqual(q.marks, 2)
        self.assertEqual(q.topic, "Computer Architecture")
        self.assertEqual(q.difficulty, "EASY")

    def test_parse_valid_true_false(self):
        """Test parsing a valid True/False question"""
        content = """QUESTION 1:
The CPU is the brain of the computer.
TYPE: TRUE_FALSE
ANSWER: TRUE
MARK: 1"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 0)

        q = result.questions[0]
        self.assertEqual(q.question_text, "The CPU is the brain of the computer.")
        self.assertEqual(q.question_type, "TRUE_FALSE")
        self.assertEqual(q.correct_answers, ["TRUE"])
        self.assertEqual(q.marks, 1)

    def test_parse_valid_multiple_select(self):
        """Test parsing a valid Multiple Select question"""
        content = """QUESTION 1:
Which of these are programming languages? (Select all that apply)
TYPE: MULTIPLE_SELECT
A. Python
B. HTML
C. JavaScript
D. CSS
ANSWER: A,C
MARK: 3"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 0)

        q = result.questions[0]
        self.assertEqual(q.question_type, "MULTIPLE_SELECT")
        self.assertEqual(len(q.options), 4)
        self.assertEqual(q.correct_answers, ["A", "C"])
        self.assertEqual(q.marks, 3)

    def test_parse_multiple_questions(self):
        """Test parsing multiple questions in one file"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2

QUESTION 2:
Is Python a programming language?
TYPE: TRUE_FALSE
ANSWER: TRUE
MARK: 1"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 2)
        self.assertEqual(len(result.errors), 0)

    def test_parse_mcq_missing_options(self):
        """Test MCQ with insufficient options"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
ANSWER: A
MARK: 2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("at least two options", result.errors[0]['message'])

    def test_parse_mcq_wrong_answer_count(self):
        """Test MCQ with wrong number of correct answers"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A,B
MARK: 2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("exactly one correct answer", result.errors[0]['message'])

    def test_parse_mcq_invalid_correct_answer(self):
        """Test MCQ with correct answer not in options"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: C
MARK: 2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn('not found in options', result.errors[0]['message'])

    def test_parse_true_false_invalid_answer(self):
        """Test True/False with invalid answer"""
        content = """QUESTION 1:
Is Python a programming language?
TYPE: TRUE_FALSE
ANSWER: YES
MARK: 1"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn('TRUE or FALSE', result.errors[0]['message'])

    def test_parse_multiple_select_min_options(self):
        """Test Multiple Select with minimum options"""
        content = """QUESTION 1:
Select the programming languages.
TYPE: MULTIPLE_SELECT
A. Python
B. JavaScript
ANSWER: A
MARK: 2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 0)

    def test_parse_multiple_select_no_correct_answers(self):
        """Test Multiple Select with no correct answers"""
        content = """QUESTION 1:
Select the programming languages.
TYPE: MULTIPLE_SELECT
A. Python
B. JavaScript
ANSWER:
MARK: 2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("at least one correct answer", result.errors[0]['message'])

    def test_parse_invalid_marks(self):
        """Test parsing with invalid marks"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: abc"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("Invalid mark value", result.errors[0]['message'])

    def test_parse_negative_marks(self):
        """Test parsing with negative marks"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: -2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("greater than zero", result.errors[0]['message'])

    def test_parse_invalid_difficulty(self):
        """Test parsing with invalid difficulty"""
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2
DIFFICULTY: IMPOSSIBLE"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("Invalid difficulty", result.errors[0]['message'])

    def test_parse_question_with_multiline_text(self):
        """Test parsing question with multi-line text"""
        content = """QUESTION 1:
What does CPU stand for?
This is a multi-line question
that spans multiple lines.
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        result = self.parser.parse(content)
        self.assertEqual(len(result.questions), 1)
        self.assertEqual(len(result.errors), 0)
        self.assertIn("multi-line", result.questions[0].question_text)
        self.assertIn("spans multiple", result.questions[0].question_text)

    def test_parse_empty_content(self):
        """Test parsing empty content"""
        result = self.parser.parse("")
        self.assertEqual(len(result.questions), 0)
        self.assertEqual(len(result.errors), 0)

    def test_parse_whitespace_only(self):
        """Test parsing whitespace only content"""
        result = self.parser.parse("   \n\n  \n  ")
        self.assertEqual(len(result.questions), 0)
        self.assertEqual(len(result.errors), 0)

    def test_to_question_data(self):
        """Test converting ParsedQuestion to Question model data"""
        parsed = ParsedQuestion(
            question_text="What does CPU stand for?",
            question_type="MCQ",
            options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
            correct_answers=["A"],
            marks=2,
            topic="Computer Architecture",
            difficulty="EASY"
        )

        data = self.parser.to_question_data(parsed)
        self.assertEqual(data['question_text'], "What does CPU stand for?")
        self.assertEqual(data['question_type'], "MCQ")
        self.assertEqual(data['options'], {"A": "Central Processing Unit", "B": "Computer Personal Unit"})
        self.assertEqual(data['correct_answers'], ["A"])
        self.assertEqual(data['marks'], 2)
        self.assertEqual(data['topic'], "Computer Architecture")
        self.assertEqual(data['difficulty'], "EASY")


class QuestionModelTestCase(TestCase):
    """Test Question model validation and behavior"""

    def setUp(self):
        self.institution = Institution.objects.create(
            name="Test University",
            institution_type="university",
            registration_number="TU",
            address="Test Address"
        )
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.admin_user,
            institution=self.institution,
            role="ADMIN"
        )
        self.lecturer_user = User.objects.create_user(
            username="lecturer",
            email="lecturer@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer_user,
            institution=self.institution,
            role="LECTURER"
        )
        self.subject = Subject.objects.create(
            title="Introduction to Computer Science",
            code="CS101",
            institution=self.institution,
            lecturer=self.lecturer_user,
            faculty="Faculty of Science",
            department="Computer Science",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

    def test_create_valid_mcq(self):
        """Test creating a valid MCQ question"""
        question = Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer_user,
            question_text="What does CPU stand for?",
            question_type="MCQ",
            options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
            correct_answers=["A"],
            marks=Decimal("2.00")
        )
        self.assertEqual(question.question_type, "MCQ")
        self.assertEqual(question.correct_answers, ["A"])
        self.assertEqual(question.marks, Decimal("2.00"))

    def test_create_valid_true_false(self):
        """Test creating a valid True/False question"""
        question = Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer_user,
            question_text="Is Python a programming language?",
            question_type="TRUE_FALSE",
            options={},
            correct_answers=["TRUE"],
            marks=Decimal("1.00")
        )
        self.assertEqual(question.question_type, "TRUE_FALSE")
        self.assertEqual(question.correct_answers, ["TRUE"])

    def test_create_valid_multiple_select(self):
        """Test creating a valid Multiple Select question"""
        question = Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer_user,
            question_text="Select programming languages",
            question_type="MULTIPLE_SELECT",
            options={"A": "Python", "B": "HTML", "C": "JavaScript"},
            correct_answers=["A", "C"],
            marks=Decimal("3.00")
        )
        self.assertEqual(question.question_type, "MULTIPLE_SELECT")
        self.assertEqual(question.correct_answers, ["A", "C"])

    def test_mcq_validation_requires_options(self):
        """Test MCQ validation requires at least 2 options"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="What does CPU stand for?",
                question_type="MCQ",
                options={"A": "Central Processing Unit"},
                correct_answers=["A"],
                marks=Decimal("2.00")
            )
        self.assertIn("at least two options", str(cm.exception))

    def test_mcq_validation_requires_one_correct_answer(self):
        """Test MCQ validation requires exactly one correct answer"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="What does CPU stand for?",
                question_type="MCQ",
                options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
                correct_answers=["A", "B"],
                marks=Decimal("2.00")
            )
        self.assertIn("exactly one correct answer", str(cm.exception))

    def test_true_false_validation_requires_one_answer(self):
        """Test True/False validation requires exactly one answer"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="Is Python a programming language?",
                question_type="TRUE_FALSE",
                options={},
                correct_answers=["TRUE", "FALSE"],
                marks=Decimal("1.00")
            )
        self.assertIn("exactly one correct answer", str(cm.exception))

    def test_true_false_validation_answer_must_be_true_or_false(self):
        """Test True/False validation requires TRUE or FALSE"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="Is Python a programming language?",
                question_type="TRUE_FALSE",
                options={},
                correct_answers=["YES"],
                marks=Decimal("1.00")
            )
        self.assertIn("TRUE or FALSE", str(cm.exception))

    def test_multiple_select_validation_requires_options(self):
        """Test Multiple Select validation requires at least 2 options"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="Select programming languages",
                question_type="MULTIPLE_SELECT",
                options={"A": "Python"},
                correct_answers=["A"],
                marks=Decimal("2.00")
            )
        self.assertIn("at least two options", str(cm.exception))

    def test_multiple_select_validation_requires_correct_answers(self):
        """Test Multiple Select validation requires at least one correct answer"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="Select programming languages",
                question_type="MULTIPLE_SELECT",
                options={"A": "Python", "B": "JavaScript"},
                correct_answers=[],
                marks=Decimal("2.00")
            )
        self.assertIn("at least one correct answer", str(cm.exception))

    def test_marks_validation_positive(self):
        """Test marks must be positive"""
        with self.assertRaises(Exception) as cm:
            Question.objects.create(
                institution=self.institution,
                subject=self.subject,
                lecturer=self.lecturer_user,
                question_text="What does CPU stand for?",
                question_type="MCQ",
                options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
                correct_answers=["A"],
                marks=Decimal("0.00")
            )
        self.assertIn("greater than zero", str(cm.exception))

    def test_option_list_property(self):
        """Test option_list property returns sorted options"""
        question = Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer_user,
            question_text="Test question",
            question_type="MCQ",
            options={"B": "Option B", "A": "Option A", "C": "Option C"},
            correct_answers=["A"],
            marks=Decimal("1.00")
        )
        option_list = question.option_list
        self.assertEqual(option_list, [("A", "Option A"), ("B", "Option B"), ("C", "Option C")])

    def test_correct_answer_display_property(self):
        """Test correct_answer_display property"""
        question = Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer_user,
            question_text="Test question",
            question_type="MULTIPLE_SELECT",
            options={"A": "Option A", "B": "Option B", "C": "Option C"},
            correct_answers=["A", "C"],
            marks=Decimal("1.00")
        )
        self.assertEqual(question.correct_answer_display, "A, C")


class QuestionAPITestCase(TestCase):
    """Test Question API endpoints"""

    def setUp(self):
        self.client = APIClient()

        # Create institution
        self.institution = Institution.objects.create(
            name="Test University",
            institution_type="university",
            registration_number="TU",
            address="Test Address"
        )

        # Create admin user
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.admin_user,
            institution=self.institution,
            role="ADMIN"
        )

        # Create lecturer 1
        self.lecturer1 = User.objects.create_user(
            username="lecturer1",
            email="lecturer1@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer1,
            institution=self.institution,
            role="LECTURER"
        )

        # Create lecturer 2
        self.lecturer2 = User.objects.create_user(
            username="lecturer2",
            email="lecturer2@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role="LECTURER"
        )

        # Create second institution for isolation testing
        self.institution2 = Institution.objects.create(
            name="Another University",
            institution_type="university",
            registration_number="AU",
            address="Another Address"
        )
        self.lecturer3 = User.objects.create_user(
            username="lecturer3",
            email="lecturer3@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer3,
            institution=self.institution2,
            role="LECTURER"
        )

        # Create subject for lecturer1
        self.subject1 = Subject.objects.create(
            title="Introduction to Computer Science",
            code="CS101",
            institution=self.institution,
            lecturer=self.lecturer1,
            faculty="Faculty of Science",
            department="Computer Science",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

        # Create subject for lecturer2
        self.subject2 = Subject.objects.create(
            title="Data Structures",
            code="CS201",
            institution=self.institution,
            lecturer=self.lecturer2,
            faculty="Faculty of Science",
            department="Computer Science",
            level=200,
            academic_session="2024/2025",
            semester="first"
        )

        # Create subject for lecturer3 (different institution)
        self.subject3 = Subject.objects.create(
            title="Networking",
            code="NET101",
            institution=self.institution2,
            lecturer=self.lecturer3,
            faculty="Faculty of Engineering",
            department="Computer Engineering",
            level=300,
            academic_session="2024/2025",
            semester="first"
        )

        # Create questions for lecturer1
        self.question1 = Question.objects.create(
            institution=self.institution,
            subject=self.subject1,
            lecturer=self.lecturer1,
            question_text="What does CPU stand for?",
            question_type="MCQ",
            options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
            correct_answers=["A"],
            marks=Decimal("2.00"),
            topic="Computer Architecture",
            difficulty="EASY"
        )

        self.question2 = Question.objects.create(
            institution=self.institution,
            subject=self.subject1,
            lecturer=self.lecturer1,
            question_text="Is Python a programming language?",
            question_type="TRUE_FALSE",
            options={},
            correct_answers=["TRUE"],
            marks=Decimal("1.00"),
            topic="Programming Basics",
            difficulty="EASY"
        )

        # Create question for lecturer2
        self.question3 = Question.objects.create(
            institution=self.institution,
            subject=self.subject2,
            lecturer=self.lecturer2,
            question_text="What is a linked list?",
            question_type="MCQ",
            options={"A": "Data structure", "B": "Algorithm", "C": "Database"},
            correct_answers=["A"],
            marks=Decimal("3.00"),
            topic="Data Structures",
            difficulty="MEDIUM"
        )

        # Create question for lecturer3 (different institution)
        self.question4 = Question.objects.create(
            institution=self.institution2,
            subject=self.subject3,
            lecturer=self.lecturer3,
            question_text="What is TCP?",
            question_type="MCQ",
            options={"A": "Transmission Control Protocol", "B": "Transfer Control Protocol"},
            correct_answers=["A"],
            marks=Decimal("2.00"),
            topic="Networking",
            difficulty="EASY"
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_list_questions_as_lecturer(self):
        """Test lecturer can list their own questions"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

    def test_list_questions_as_admin(self):
        """Test admin can list all questions in institution"""
        self.authenticate(self.admin_user)
        response = self.client.get('/api/questions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 3)

    def test_list_questions_lecturer2_only_sees_own(self):
        """Test lecturer2 only sees their own questions"""
        self.authenticate(self.lecturer2)
        response = self.client.get('/api/questions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['id'], str(self.question3.id))

    def test_lecturer_cannot_see_other_institution_questions(self):
        """Test lecturer cannot see questions from another institution"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should not see lecturer3's question
        question_ids = [q['id'] for q in response.data['results']]
        self.assertNotIn(str(self.question4.id), question_ids)

    def test_create_question_as_lecturer(self):
        """Test lecturer can create question for their subject"""
        self.authenticate(self.lecturer1)
        data = {
            "subject": str(self.subject1.id),
            "question_text": "What is RAM?",
            "question_type": "MCQ",
            "options": {"A": "Random Access Memory", "B": "Read Access Memory"},
            "correct_answers": ["A"],
            "marks": "2.00"
        }
        response = self.client.post('/api/questions/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['question_text'], "What is RAM?")
        self.assertEqual(response.data['lecturer'], self.lecturer1.id)

    def test_create_question_for_other_lecturer_subject_fails(self):
        """Test lecturer cannot create question for another lecturer's subject"""
        self.authenticate(self.lecturer1)
        data = {
            "subject": str(self.subject2.id),  # lecturer2's subject
            "question_text": "What is RAM?",
            "question_type": "MCQ",
            "options": {"A": "Random Access Memory", "B": "Read Access Memory"},
            "correct_answers": ["A"],
            "marks": "2.00"
        }
        response = self.client.post('/api/questions/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_can_create_question_for_any_subject(self):
        """Test admin can create question for any subject in institution"""
        self.authenticate(self.admin_user)
        data = {
            "subject": str(self.subject2.id),
            "question_text": "Admin question",
            "question_type": "MCQ",
            "options": {"A": "Option A", "B": "Option B"},
            "correct_answers": ["A"],
            "marks": "2.00"
        }
        response = self.client.post('/api/questions/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_retrieve_question(self):
        """Test retrieving a single question"""
        self.authenticate(self.lecturer1)
        response = self.client.get(f'/api/questions/{self.question1.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['question_text'], "What does CPU stand for?")

    def test_update_question(self):
        """Test updating a question"""
        self.authenticate(self.lecturer1)
        data = {
            "question_text": "Updated question text",
            "marks": "3.00"
        }
        response = self.client.patch(f'/api/questions/{self.question1.id}/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['question_text'], "Updated question text")
        self.assertEqual(response.data['marks'], "3.00")

    def test_delete_question(self):
        """Test deleting a question (soft delete)"""
        self.authenticate(self.lecturer1)
        response = self.client.delete(f'/api/questions/{self.question1.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Verify it's soft deleted
        self.question1.refresh_from_db()
        self.assertFalse(self.question1.is_active)

    def test_cannot_access_other_lecturer_question(self):
        """Test lecturer cannot access another lecturer's question"""
        self.authenticate(self.lecturer1)
        response = self.client.get(f'/api/questions/{self.question3.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_access_other_institution_question(self):
        """Test lecturer cannot access question from another institution"""
        self.authenticate(self.lecturer1)
        response = self.client.get(f'/api/questions/{self.question4.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_filter_by_subject(self):
        """Test filtering questions by subject"""
        self.authenticate(self.lecturer1)
        response = self.client.get(f'/api/questions/by-subject/{self.subject1.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

    def test_search_by_question_text(self):
        """Test search by question text"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?search=CPU')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['question_text'], "What does CPU stand for?")

    def test_filter_by_course_code(self):
        """Test filter by course code"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?course_code=CS101')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

    def test_filter_by_question_type(self):
        """Test filter by question type"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?type=MCQ')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['question_type'], 'MCQ')

    def test_filter_by_topic(self):
        """Test filter by topic"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?topic=Computer')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['topic'], 'Computer Architecture')

    def test_filter_by_difficulty(self):
        """Test filter by difficulty"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?difficulty=EASY')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

    def test_filter_by_active_status(self):
        """Test filter by active/inactive status"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?is_active=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

        # Deactivate one
        self.question1.is_active = False
        self.question1.save()

        response = self.client.get('/api/questions/?is_active=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

        response = self.client.get('/api/questions/?is_active=false')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_combined_filters(self):
        """Test combining multiple filters"""
        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/?type=MCQ&topic=Computer&difficulty=EASY')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_bulk_deactivate(self):
        """Test bulk deactivating questions"""
        self.authenticate(self.lecturer1)
        data = {
            "question_ids": [str(self.question1.id), str(self.question2.id)],
            "action": "deactivate"
        }
        response = self.client.post('/api/questions/bulk-action/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.question1.refresh_from_db()
        self.question2.refresh_from_db()
        self.assertFalse(self.question1.is_active)
        self.assertFalse(self.question2.is_active)

    def test_bulk_activate(self):
        """Test bulk activating questions"""
        # First deactivate
        self.question1.is_active = False
        self.question1.save()

        self.authenticate(self.lecturer1)
        data = {
            "question_ids": [str(self.question1.id)],
            "action": "activate"
        }
        response = self.client.post('/api/questions/bulk-action/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.question1.refresh_from_db()
        self.assertTrue(self.question1.is_active)

    def test_admin_sees_institution_questions_only(self):
        """Test admin only sees questions from their institution"""
        self.authenticate(self.admin_user)
        response = self.client.get('/api/questions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Admin sees 3 questions (from lecturer1 and lecturer2 in same institution)
        self.assertEqual(len(response.data['results']), 3)
        # Should not see lecturer3's question from institution2
        question_ids = [q['id'] for q in response.data['results']]
        self.assertNotIn(str(self.question4.id), question_ids)


class QuestionImportTestCase(TestCase):
    """Test Question Import functionality"""

    def setUp(self):
        self.client = APIClient()

        # Create institution
        self.institution = Institution.objects.create(
            name="Test University",
            institution_type="university",
            registration_number="TU",
            address="Test Address"
        )

        # Create admin
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.admin_user,
            institution=self.institution,
            role="ADMIN"
        )

        # Create lecturer
        self.lecturer = User.objects.create_user(
            username="lecturer",
            email="lecturer@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role="LECTURER"
        )

        # Create another lecturer for isolation testing
        self.lecturer2 = User.objects.create_user(
            username="lecturer2",
            email="lecturer2@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role="LECTURER"
        )

        # Create subject
        self.subject = Subject.objects.create(
            title="Introduction to Computer Science",
            code="CS101",
            institution=self.institution,
            lecturer=self.lecturer,
            faculty="Faculty of Science",
            department="Computer Science",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_import_preview_valid_file(self):
        """Test importing a valid TXT file"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2
TOPIC: Computer Architecture
DIFFICULTY: EASY

QUESTION 2:
Is Python a programming language?
TYPE: TRUE_FALSE
ANSWER: TRUE
MARK: 1"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['total_questions'], 2)
        self.assertEqual(response.data['valid_questions'], 2)
        self.assertEqual(response.data['invalid_questions'], 0)
        self.assertEqual(response.data['duplicate_questions'], 0)
        self.assertEqual(response.data['status'], 'pending')

    def test_import_preview_pasted_text(self):
        """Test importing pasted text"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'text_content': content,
                'source_type': 'text',
                'subject_id': str(self.subject.id)
            },
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['total_questions'], 1)
        self.assertEqual(response.data['valid_questions'], 1)

    def test_import_preview_with_errors(self):
        """Test import preview shows validation errors"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
ANSWER: A
MARK: 2

QUESTION 2:
Is Python a programming language?
TYPE: TRUE_FALSE
ANSWER: YES
MARK: 1"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['total_questions'], 2)
        self.assertEqual(response.data['valid_questions'], 0)  # First has no options, second has invalid answer
        self.assertEqual(response.data['invalid_questions'], 2)

    def test_import_preview_detects_duplicates_in_import(self):
        """Test import preview detects duplicates within the same import"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2

QUESTION 2:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['total_questions'], 2)
        self.assertEqual(response.data['duplicate_questions'], 1)
        self.assertEqual(response.data['valid_questions'], 1)

    def test_import_preview_detects_duplicates_in_db(self):
        """Test import preview detects duplicates already in database"""
        # Create existing question
        Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer,
            question_text="What does CPU stand for?",
            question_type="MCQ",
            options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
            correct_answers=["A"],
            marks=Decimal("2.00")
        )

        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['total_questions'], 1)
        self.assertEqual(response.data['duplicate_questions'], 1)
        self.assertEqual(response.data['valid_questions'], 0)

    def test_import_confirm(self):
        """Test confirming an import batch"""
        self.authenticate(self.lecturer)

        # First create preview
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Now confirm
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data['questions']), 1)

        # Verify question was created
        questions = Question.objects.filter(subject=self.subject)
        self.assertEqual(questions.count(), 1)
        self.assertEqual(questions.first().question_text, "What does CPU stand for?")

    def test_import_confirm_revalidates_stored_preview_data(self):
        """Test that confirmation revalidates the stored preview data"""
        self.authenticate(self.lecturer)

        # Create preview with valid data
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Manually corrupt the preview data to have invalid marks
        import_batch = ImportBatch.objects.get(id=import_batch_id)
        preview_data = import_batch.preview_data
        preview_data['questions'][0]['marks'] = 'invalid'
        import_batch.preview_data = preview_data
        import_batch.save()

        # Confirmation should fail due to revalidation
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Validation failed', str(response.data))

    def test_import_confirm_detects_existing_db_duplicates(self):
        """Test that confirmation rechecks duplicates against current DB"""
        self.authenticate(self.lecturer)

        # Create preview
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Create the same question in DB before confirming
        Question.objects.create(
            institution=self.institution,
            subject=self.subject,
            lecturer=self.lecturer,
            question_text="What does CPU stand for?",
            question_type="MCQ",
            options={"A": "Central Processing Unit", "B": "Computer Personal Unit"},
            correct_answers=["A"],
            marks=Decimal("2.00")
        )

        # Confirmation should fail due to duplicate check
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Duplicate question detected', str(response.data))

    def test_import_confirm_detects_batch_duplicates(self):
        """Test that confirmation rechecks duplicates within the batch"""
        self.authenticate(self.lecturer)

        # Create preview with duplicate questions in the batch
        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2

QUESTION 2:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Confirmation should fail due to duplicate check
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Duplicate question detected', str(response.data))

    def test_import_confirm_cannot_confirm_twice(self):
        """Test that a batch cannot be confirmed twice"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # First confirmation
        response1 = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)

        # Second confirmation should fail
        response2 = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        self.assertEqual(response2.status_code, status.HTTP_404_NOT_FOUND)

    def test_import_cancel(self):
        """Test cancelling an import batch"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Cancel
        response = self.client.post(
            '/api/questions/import/cancel/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify batch is cancelled
        import_batch = ImportBatch.objects.get(id=import_batch_id)
        self.assertEqual(import_batch.status, 'cancelled')

    def test_import_cancelled_batch_cannot_be_confirmed(self):
        """Test that a cancelled batch cannot be confirmed"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Cancel
        self.client.post(
            '/api/questions/import/cancel/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        # Try to confirm
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_import_expired_batch_cannot_be_confirmed(self):
        """Test that an expired batch cannot be confirmed"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Manually expire the batch
        import_batch = ImportBatch.objects.get(id=import_batch_id)
        import_batch.expires_at = timezone.now() - timedelta(hours=1)
        import_batch.save()

        # Try to confirm
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('expired', str(response.data).lower())

    def test_import_unauthorized_lecturer_cannot_confirm(self):
        """Test that another lecturer cannot confirm a batch"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Try to confirm with another lecturer
        self.authenticate(self.lecturer2)
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_import_failed_import_creates_no_questions(self):
        """Test that a failed import creates no partial Question records"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Manually corrupt the preview data
        import_batch = ImportBatch.objects.get(id=import_batch_id)
        preview_data = import_batch.preview_data
        preview_data['questions'][0]['marks'] = 'invalid'
        import_batch.preview_data = preview_data
        import_batch.save()

        # Confirmation should fail
        response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Verify no questions were created
        questions = Question.objects.filter(subject=self.subject)
        self.assertEqual(questions.count(), 0)

    def test_import_history(self):
        """Test import history endpoint"""
        self.authenticate(self.lecturer)

        # Create some import batches
        ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            subject=self.subject,
            file_name='test1.txt',
            source_type='file',
            status='confirmed',
            total_questions=5,
            valid_questions=5,
            invalid_questions=0,
            duplicate_questions=0,
            preview_data={}
        )

        ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            subject=self.subject,
            file_name='test2.txt',
            source_type='file',
            status='cancelled',
            total_questions=3,
            valid_questions=2,
            invalid_questions=1,
            duplicate_questions=0,
            preview_data={}
        )

        response = self.client.get('/api/questions/import/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

    def test_import_file_size_limit(self):
        """Test file size limit enforcement"""
        self.authenticate(self.lecturer)

        # Create a file larger than 5MB
        large_content = "QUESTION 1:\nTest question\nTYPE: MCQ\nA. Option A\nB. Option B\nANSWER: A\nMARK: 1\n\n" * 100000
        file = BytesIO(large_content.encode('utf-8'))
        file.name = 'large.txt'

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('5MB', str(response.data))

    def test_import_invalid_file_type(self):
        """Test invalid file type rejection"""
        self.authenticate(self.lecturer)

        file = BytesIO(b"test content")
        file.name = 'questions.pdf'

        response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('.txt', str(response.data))


class QuestionImportPreviewEditTestCase(TestCase):
    """Test preview editing endpoint"""

    def setUp(self):
        self.client = APIClient()

        # Create institution
        self.institution = Institution.objects.create(
            name="Test University",
            institution_type="university",
            registration_number="TU",
            address="Test Address"
        )

        # Create lecturer
        self.lecturer = User.objects.create_user(
            username="lecturer",
            email="lecturer@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role="LECTURER"
        )

        # Create another lecturer for isolation testing
        self.lecturer2 = User.objects.create_user(
            username="lecturer2",
            email="lecturer2@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution,
            role="LECTURER"
        )

        # Create subject
        self.subject = Subject.objects.create(
            title="Introduction to Computer Science",
            code="CS101",
            institution=self.institution,
            lecturer=self.lecturer,
            faculty="Faculty of Science",
            department="Computer Science",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_owner_can_edit_pending_batch(self):
        """Test owner can edit a pending batch"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Edit the preview - correct the question
        corrected_questions = [{
            'question_text': 'What does CPU stand for? (Corrected)',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit', 'C': 'Central Program Unit'},
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': 'Computer Architecture',
            'difficulty': 'EASY'
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['parsed_questions'][0]['question_text'], 'What does CPU stand for? (Corrected)')
        self.assertEqual(response.data['parsed_questions'][0]['options']['C'], 'Central Program Unit')

    def test_another_lecturer_cannot_edit_batch(self):
        """Test another lecturer cannot edit a batch"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Try to edit with another lecturer
        self.authenticate(self.lecturer2)
        corrected_questions = [{
            'question_text': 'What does CPU stand for?',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit'},
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': '',
            'difficulty': ''
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_confirmed_batch_cannot_be_edited(self):
        """Test confirmed batch cannot be edited"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Confirm first
        self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        # Try to edit
        corrected_questions = [{
            'question_text': 'What does CPU stand for?',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit'},
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': '',
            'difficulty': ''
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cancelled_batch_cannot_be_edited(self):
        """Test cancelled batch cannot be edited"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Cancel
        self.client.post(
            '/api/questions/import/cancel/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        # Try to edit
        corrected_questions = [{
            'question_text': 'What does CPU stand for?',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit'},
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': '',
            'difficulty': ''
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_expired_batch_cannot_be_edited(self):
        """Test expired batch cannot be edited"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Manually expire
        import_batch = ImportBatch.objects.get(id=import_batch_id)
        import_batch.expires_at = timezone.now() - timedelta(hours=1)
        import_batch.save()

        # Try to edit
        corrected_questions = [{
            'question_text': 'What does CPU stand for?',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit'},
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': '',
            'difficulty': ''
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('expired', str(response.data).lower())

    def test_invalid_corrections_rejected(self):
        """Test invalid corrections are rejected with useful error messages"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Try to edit with invalid data (missing options)
        corrected_questions = [{
            'question_text': 'What does CPU stand for?',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit'},  # Only one option - invalid
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': '',
            'difficulty': ''
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # The endpoint should validate and return errors
        # Note: The edit endpoint does validation but doesn't fail on invalid questions - it marks them as invalid
        # Let's check that the question is marked as invalid
        self.assertEqual(response.data['invalid_questions'], 1)
        self.assertEqual(response.data['valid_questions'], 0)

    def test_editing_does_not_create_questions(self):
        """Test editing preview does not create Question records"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Edit the preview
        corrected_questions = [{
            'question_text': 'What does CPU stand for? (Edited)',
            'question_type': 'MCQ',
            'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit'},
            'correct_answers': ['A'],
            'marks': '2.00',
            'topic': '',
            'difficulty': ''
        }]

        response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify no questions were created
        questions = Question.objects.filter(subject=self.subject)
        self.assertEqual(questions.count(), 0)


class QuestionImportHistoryAdminTestCase(TestCase):
    """Test administrator import history"""

    def setUp(self):
        self.client = APIClient()

        # Create institution 1
        self.institution1 = Institution.objects.create(
            name="Test University 1",
            institution_type="university",
            registration_number="TU1",
            address="Test Address 1"
        )

        # Create institution 2
        self.institution2 = Institution.objects.create(
            name="Test University 2",
            institution_type="university",
            registration_number="TU2",
            address="Test Address 2"
        )

        # Create admin for institution 1
        self.admin1 = User.objects.create_user(
            username="admin1",
            email="admin1@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.admin1,
            institution=self.institution1,
            role="ADMIN"
        )

        # Create admin for institution 2
        self.admin2 = User.objects.create_user(
            username="admin2",
            email="admin2@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.admin2,
            institution=self.institution2,
            role="ADMIN"
        )

        # Create lecturer in institution 1
        self.lecturer1 = User.objects.create_user(
            username="lecturer1",
            email="lecturer1@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer1,
            institution=self.institution1,
            role="LECTURER"
        )

        # Create lecturer in institution 2
        self.lecturer2 = User.objects.create_user(
            username="lecturer2",
            email="lecturer2@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer2,
            institution=self.institution2,
            role="LECTURER"
        )

        # Create subjects
        self.subject1 = Subject.objects.create(
            title="CS101",
            code="CS101",
            institution=self.institution1,
            lecturer=self.lecturer1,
            faculty="Science",
            department="CS",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

        self.subject2 = Subject.objects.create(
            title="NET101",
            code="NET101",
            institution=self.institution2,
            lecturer=self.lecturer2,
            faculty="Engineering",
            department="Networking",
            level=200,
            academic_session="2024/2025",
            semester="first"
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_admin_sees_batches_from_own_institution(self):
        """Test admin sees batches from lecturers in their institution"""
        # Create batch for lecturer1
        ImportBatch.objects.create(
            lecturer=self.lecturer1,
            institution=self.institution1,
            subject=self.subject1,
            file_name='test1.txt',
            source_type='file',
            status='confirmed',
            total_questions=5,
            valid_questions=5,
            invalid_questions=0,
            duplicate_questions=0,
            preview_data={}
        )

        # Create batch for lecturer2 (different institution)
        ImportBatch.objects.create(
            lecturer=self.lecturer2,
            institution=self.institution2,
            subject=self.subject2,
            file_name='test2.txt',
            source_type='file',
            status='confirmed',
            total_questions=3,
            valid_questions=3,
            invalid_questions=0,
            duplicate_questions=0,
            preview_data={}
        )

        self.authenticate(self.admin1)
        response = self.client.get('/api/questions/import/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['file_name'], 'test1.txt')

    def test_admin_cannot_see_other_institution_batches(self):
        """Test admin cannot see batches from another institution"""
        # Create batch for lecturer2 (institution 2)
        ImportBatch.objects.create(
            lecturer=self.lecturer2,
            institution=self.institution2,
            subject=self.subject2,
            file_name='test2.txt',
            source_type='file',
            status='confirmed',
            total_questions=3,
            valid_questions=3,
            invalid_questions=0,
            duplicate_questions=0,
            preview_data={}
        )

        self.authenticate(self.admin1)
        response = self.client.get('/api/questions/import/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 0)

    def test_lecturer_sees_only_own_batches(self):
        """Test lecturer sees only their own batches"""
        # Create batch for lecturer1
        ImportBatch.objects.create(
            lecturer=self.lecturer1,
            institution=self.institution1,
            subject=self.subject1,
            file_name='test1.txt',
            source_type='file',
            status='confirmed',
            total_questions=5,
            valid_questions=5,
            invalid_questions=0,
            duplicate_questions=0,
            preview_data={}
        )

        # Create another batch for lecturer1
        ImportBatch.objects.create(
            lecturer=self.lecturer1,
            institution=self.institution1,
            subject=self.subject1,
            file_name='test2.txt',
            source_type='file',
            status='cancelled',
            total_questions=3,
            valid_questions=2,
            invalid_questions=1,
            duplicate_questions=0,
            preview_data={}
        )

        self.authenticate(self.lecturer1)
        response = self.client.get('/api/questions/import/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

    def test_history_pagination(self):
        """Test history endpoint pagination"""
        # Create 25 batches
        for i in range(25):
            ImportBatch.objects.create(
                lecturer=self.lecturer1,
                institution=self.institution1,
                subject=self.subject1,
                file_name=f'test{i}.txt',
                source_type='file',
                status='confirmed',
                total_questions=1,
                valid_questions=1,
                invalid_questions=0,
                duplicate_questions=0,
                preview_data={}
            )

        self.authenticate(self.admin1)
        response = self.client.get('/api/questions/import/history/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Default page size is 20
        self.assertEqual(len(response.data['results']), 20)
        self.assertIn('next', response.data)


class QuestionImportExpiryTestCase(TestCase):
    """Test ImportBatch expiry functionality"""

    def setUp(self):
        self.institution = Institution.objects.create(
            name="Test University",
            institution_type="university",
            registration_number="TU",
            address="Test Address"
        )
        self.lecturer = User.objects.create_user(
            username="lecturer",
            email="lecturer@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role="LECTURER"
        )
        self.subject = Subject.objects.create(
            title="Introduction to Computer Science",
            code="CS101",
            institution=self.institution,
            lecturer=self.lecturer,
            faculty="Faculty of Science",
            department="Computer Science",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

    def test_import_batch_expiry(self):
        """Test import batch expires after 24 hours"""
        import_batch = ImportBatch.objects.create(
            lecturer=self.lecturer,
            institution=self.institution,
            subject=self.subject,
            file_name='test.txt',
            source_type='file',
            status='pending',
            total_questions=1,
            valid_questions=1,
            invalid_questions=0,
            duplicate_questions=0,
            preview_data={}
        )

        # Should not be expired initially
        self.assertFalse(import_batch.is_expired)
        self.assertTrue(import_batch.can_confirm)

        # Manually set expires_at to past
        import_batch.expires_at = timezone.now() - timedelta(hours=1)
        import_batch.save()

        # Should be expired now
        import_batch.refresh_from_db()
        self.assertTrue(import_batch.is_expired)
        self.assertFalse(import_batch.can_confirm)


class QuestionIntegrationTestCase(TestCase):
    """Integration tests for question functionality"""

    def setUp(self):
        self.client = APIClient()

        self.institution = Institution.objects.create(
            name="Test University",
            institution_type="university",
            registration_number="TU",
            address="Test Address"
        )

        self.lecturer = User.objects.create_user(
            username="lecturer",
            email="lecturer@test.com",
            password="password123"
        )
        UserProfile.objects.create(
            user=self.lecturer,
            institution=self.institution,
            role="LECTURER"
        )

        self.subject = Subject.objects.create(
            title="Introduction to Computer Science",
            code="CS101",
            institution=self.institution,
            lecturer=self.lecturer,
            faculty="Faculty of Science",
            department="Computer Science",
            level=100,
            academic_session="2024/2025",
            semester="first"
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_full_import_workflow(self):
        """Test complete import workflow: preview -> confirm"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2
TOPIC: Computer Architecture
DIFFICULTY: EASY

QUESTION 2:
Is Python a programming language?
TYPE: TRUE_FALSE
ANSWER: TRUE
MARK: 1
TOPIC: Programming Basics
DIFFICULTY: EASY

QUESTION 3:
Select the web technologies (multiple select)
TYPE: MULTIPLE_SELECT
A. HTML
B. CSS
C. Python
D. JavaScript
ANSWER: A,B,D
MARK: 3
TOPIC: Web Development
DIFFICULTY: MEDIUM"""

        # Preview
        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(preview_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(preview_response.data['valid_questions'], 3)
        import_batch_id = preview_response.data['id']

        # Confirm
        confirm_response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(confirm_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(confirm_response.data['questions']), 3)

        # Verify all questions created correctly
        questions = Question.objects.filter(subject=self.subject).order_by('created_at')
        self.assertEqual(questions.count(), 3)

        q1 = questions[0]
        self.assertEqual(q1.question_text, "What does CPU stand for?")
        self.assertEqual(q1.question_type, "MCQ")
        self.assertEqual(q1.correct_answers, ["A"])
        self.assertEqual(q1.marks, Decimal("2.00"))
        self.assertEqual(q1.topic, "Computer Architecture")
        self.assertEqual(q1.difficulty, "EASY")

        q2 = questions[1]
        self.assertEqual(q2.question_text, "Is Python a programming language?")
        self.assertEqual(q2.question_type, "TRUE_FALSE")
        self.assertEqual(q2.correct_answers, ["TRUE"])
        self.assertEqual(q2.marks, Decimal("1.00"))

        q3 = questions[2]
        self.assertEqual(q3.question_text, "Select the web technologies (multiple select)")
        self.assertEqual(q3.question_type, "MULTIPLE_SELECT")
        self.assertEqual(set(q3.correct_answers), {"A", "B", "D"})
        self.assertEqual(q3.marks, Decimal("3.00"))

    def test_import_workflow_with_preview_edit(self):
        """Test complete import workflow with preview editing"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        # Preview
        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        self.assertEqual(preview_response.status_code, status.HTTP_201_CREATED)
        import_batch_id = preview_response.data['id']

        # Edit the preview to add a second question
        corrected_questions = [
            {
                'question_text': 'What does CPU stand for?',
                'question_type': 'MCQ',
                'options': {'A': 'Central Processing Unit', 'B': 'Computer Personal Unit', 'C': 'Central Program Unit'},
                'correct_answers': ['A'],
                'marks': '2.00',
                'topic': 'Computer Architecture',
                'difficulty': 'EASY'
            },
            {
                'question_text': 'Is Python a programming language?',
                'question_type': 'TRUE_FALSE',
                'options': {},
                'correct_answers': ['TRUE'],
                'marks': '1.00',
                'topic': 'Programming Basics',
                'difficulty': 'EASY'
            }
        ]

        edit_response = self.client.patch(
            f'/api/questions/import/preview/{import_batch_id}/',
            {'questions': corrected_questions},
            format='json'
        )

        self.assertEqual(edit_response.status_code, status.HTTP_200_OK)
        self.assertEqual(edit_response.data['valid_questions'], 2)

        # Confirm
        confirm_response = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        self.assertEqual(confirm_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(confirm_response.data['questions']), 2)

        # Verify both questions created
        questions = Question.objects.filter(subject=self.subject)
        self.assertEqual(questions.count(), 2)

    def test_question_crud_workflow(self):
        """Test complete CRUD workflow for questions"""
        self.authenticate(self.lecturer)

        # Create
        create_data = {
            "subject": str(self.subject.id),
            "question_text": "What is RAM?",
            "question_type": "MCQ",
            "options": {"A": "Random Access Memory", "B": "Read Access Memory"},
            "correct_answers": ["A"],
            "marks": "2.00"
        }
        create_response = self.client.post('/api/questions/', create_data, format='json')
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        question_id = create_response.data['id']

        # Retrieve
        retrieve_response = self.client.get(f'/api/questions/{question_id}/')
        self.assertEqual(retrieve_response.status_code, status.HTTP_200_OK)
        self.assertEqual(retrieve_response.data['question_text'], "What is RAM?")

        # Update
        update_response = self.client.patch(
            f'/api/questions/{question_id}/',
            {"question_text": "What does RAM stand for?", "marks": "3.00"},
            format='json'
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['question_text'], "What does RAM stand for?")
        self.assertEqual(update_response.data['marks'], "3.00")

        # Delete (soft delete)
        delete_response = self.client.delete(f'/api/questions/{question_id}/')
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)

        # Verify soft deleted
        question = Question.objects.get(id=question_id)
        self.assertFalse(question.is_active)

    def test_concurrent_confirmation_prevention(self):
        """Test that concurrent confirmation attempts cannot create duplicate records"""
        self.authenticate(self.lecturer)

        content = """QUESTION 1:
What does CPU stand for?
TYPE: MCQ
A. Central Processing Unit
B. Computer Personal Unit
ANSWER: A
MARK: 2"""

        file = BytesIO(content.encode('utf-8'))
        file.name = 'questions.txt'

        preview_response = self.client.post(
            '/api/questions/import/preview/',
            {
                'file': file,
                'source_type': 'file',
                'subject_id': str(self.subject.id)
            },
            format='multipart'
        )

        import_batch_id = preview_response.data['id']

        # Simulate two rapid confirmation requests
        response1 = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )
        response2 = self.client.post(
            '/api/questions/import/confirm/',
            {'import_batch_id': import_batch_id},
            format='json'
        )

        # First should succeed, second should fail
        success_count = sum(1 for r in [response1, response2] if r.status_code == status.HTTP_201_CREATED)
        fail_count = sum(1 for r in [response1, response2] if r.status_code == status.HTTP_404_NOT_FOUND)

        self.assertEqual(success_count, 1)
        self.assertEqual(fail_count, 1)

        # Verify only one question was created
        questions = Question.objects.filter(subject=self.subject)
        self.assertEqual(questions.count(), 1)