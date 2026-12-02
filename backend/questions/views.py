from rest_framework import status, viewsets, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Question
from .import_models import ImportBatch
from .serializers import (
    QuestionSerializer,
    QuestionListSerializer,
    QuestionImportPreviewSerializer,
    ImportBatchPreviewSerializer,
    ImportBatchConfirmSerializer,
    QuestionBulkActionSerializer,
    ParsedQuestionSerializer,
    QuestionImportPreviewUpdateSerializer,
)
from .permissions import IsQuestionOwner, CanManageQuestion, IsImportBatchOwner
from .parser import QuestionParser
from subjects.models import Subject


class QuestionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Question CRUD operations.
    Lecturers can manage their own questions.
    Admins can manage all questions in their institution.
    """
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [CanManageQuestion]

    def get_serializer_class(self):
        if self.action == 'list':
            return QuestionListSerializer
        return QuestionSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'ADMIN'):
            if hasattr(user, 'profile'):
                return Question.objects.filter(institution=user.profile.institution)
            return Question.objects.all()
        return Question.objects.filter(lecturer=user)

    def perform_create(self, serializer):
        subject = serializer.validated_data['subject']
        # Ensure the subject belongs to the user's institution
        if hasattr(self.request.user, 'profile') and self.request.user.profile.role != 'ADMIN':
            if subject.lecturer != self.request.user:
                raise ValidationError({'subject': 'You can only add questions to your own subjects.'})
        serializer.save(
            institution=subject.institution,
            lecturer=self.request.user
        )

    def destroy(self, request, *args, **kwargs):
        """Soft delete - deactivate question instead of hard delete"""
        instance = self.get_object()
        instance.is_active = False
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def list(self, request, *args, **kwargs):
        """List questions with search and filtering"""
        queryset = self.get_queryset()

        # Search by question text
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(question_text__icontains=search)

        # Filter by subject ID
        subject_id = request.query_params.get('subject')
        if subject_id:
            queryset = queryset.filter(subject_id=subject_id)

        # Filter by course code (via subject)
        course_code = request.query_params.get('course_code')
        if course_code:
            queryset = queryset.filter(subject__code__icontains=course_code)

        # Filter by question type
        question_type = request.query_params.get('type')
        if question_type:
            queryset = queryset.filter(question_type=question_type)

        # Filter by topic
        topic = request.query_params.get('topic')
        if topic:
            queryset = queryset.filter(topic__icontains=topic)

        # Filter by difficulty
        difficulty = request.query_params.get('difficulty')
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)

        # Filter by active/inactive status
        is_active = request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='by-subject/(?P<subject_id>[^/.]+)')
    def by_subject(self, request, subject_id=None):
        """Get questions for a specific subject"""
        try:
            subject = Subject.objects.get(id=subject_id)
        except Subject.DoesNotExist:
            return Response({'detail': 'Subject not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Check permission
        if not (request.user.is_superuser or
                (hasattr(request.user, 'profile') and request.user.profile.role == 'ADMIN' and
                 subject.institution == request.user.profile.institution) or
                subject.lecturer == request.user):
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)

        questions = self.get_queryset().filter(subject=subject)

        # Apply filters
        question_type = request.query_params.get('type')
        if question_type:
            questions = questions.filter(question_type=question_type)

        topic = request.query_params.get('topic')
        if topic:
            questions = questions.filter(topic__icontains=topic)

        difficulty = request.query_params.get('difficulty')
        if difficulty:
            questions = questions.filter(difficulty=difficulty)

        is_active = request.query_params.get('is_active')
        if is_active is not None:
            questions = questions.filter(is_active=is_active.lower() == 'true')

        page = self.paginate_queryset(questions)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(questions, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='bulk-action')
    def bulk_action(self, request):
        """Bulk activate, or deactivate questions (archival only, no permanent delete)"""
        serializer = QuestionBulkActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question_ids = serializer.validated_data['question_ids']
        action = serializer.validated_data['action']

        questions = self.get_queryset().filter(id__in=question_ids)

        if action == 'delete':
            # TODO: When examination-attempt models are implemented, add check here
            # to prevent deactivating questions referenced by examination attempts.
            # For now, we'll do a soft delete (deactivate).
            count = questions.count()
            questions.update(is_active=False)
            return Response({'detail': f'{count} questions deactivated.'})
        elif action == 'activate':
            count = questions.update(is_active=True)
            return Response({'detail': f'{count} questions activated.'})
        elif action == 'deactivate':
            count = questions.update(is_active=False)
            return Response({'detail': f'{count} questions deactivated.'})

        return Response({'detail': 'Invalid action.'}, status=status.HTTP_400_BAD_REQUEST)


class QuestionImportPreviewView(generics.GenericAPIView):
    """
    Preview TXT question import - parse and validate without saving.
    """
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    serializer_class = QuestionImportPreviewSerializer
    permission_classes = [CanManageQuestion]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        file = serializer.validated_data.get('file')
        text_content = serializer.validated_data.get('text_content', '')
        source_type = serializer.validated_data.get('source_type')
        subject_id = request.data.get('subject_id')

        if not subject_id:
            return Response(
                {'detail': 'subject_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            subject = Subject.objects.get(id=subject_id)
        except Subject.DoesNotExist:
            return Response(
                {'detail': 'Subject not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check permission
        if not (request.user.is_superuser or
                (hasattr(request.user, 'profile') and request.user.profile.role == 'ADMIN' and
                 subject.institution == request.user.profile.institution) or
                subject.lecturer == request.user):
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)

        # Get content
        if source_type == 'file' and file:
            content = file.read().decode('utf-8')
            file_name = file.name
        else:
            content = text_content
            file_name = 'pasted_text.txt'

        # Parse content
        parser = QuestionParser()
        result = parser.parse(content)

        # Check for duplicates within the import
        question_texts = {}
        for q in result.questions:
            key = (q.question_text.strip().lower(), q.question_type)
            if key in question_texts:
                question_texts[key].append(q.block_number)
            else:
                question_texts[key] = [q.block_number]

        # Track seen keys to count only extra copies as duplicates
        seen_keys = set()

        # Build preview data
        preview_questions = []
        valid_count = 0
        invalid_count = 0
        duplicate_count = 0

        # Check for existing questions in database (same subject)
        existing_questions = set(
            Question.objects.filter(subject=subject, is_active=True)
            .values_list('question_text', 'question_type')
        )
        # Normalize to lowercase for case-insensitive comparison
        existing_questions = {(text.strip().lower(), qtype) for text, qtype in existing_questions}

        for q in result.questions:
            key = (q.question_text.strip().lower(), q.question_type)
            is_duplicate_in_import = key in seen_keys
            is_duplicate_in_db = key in existing_questions
            is_duplicate = is_duplicate_in_import or is_duplicate_in_db

            # Mark as seen for next iteration
            seen_keys.add(key)

            # Get errors for this question
            q_errors = [e for e in result.errors if e.get('block') == q.block_number]
            is_valid = len(q_errors) == 0 and not is_duplicate

            if is_valid:
                valid_count += 1
            else:
                invalid_count += 1

            if is_duplicate:
                duplicate_count += 1

            preview_questions.append({
                'block_number': q.block_number,
                'question_text': q.question_text,
                'question_type': q.question_type,
                'options': q.options,
                'correct_answers': q.correct_answers,
                'marks': str(q.marks),
                'topic': q.topic,
                'difficulty': q.difficulty,
                'is_valid': is_valid,
                'is_duplicate': is_duplicate,
                'errors': q_errors
            })

        # Create ImportBatch record
        import_batch = ImportBatch.objects.create(
            lecturer=request.user,
            institution=subject.institution,
            subject=subject,
            file_name=file_name,
            source_type=source_type,
            status='pending',
            total_questions=len(result.questions),
            valid_questions=valid_count,
            invalid_questions=invalid_count,
            duplicate_questions=duplicate_count,
            preview_data={
                'questions': preview_questions,
                'source_content': content
            }
        )

        response_serializer = ImportBatchPreviewSerializer(import_batch)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class QuestionImportPreviewUpdateView(generics.GenericAPIView):
    """
    Edit a pending import batch's preview data before confirmation.
    """
    parser_classes = [JSONParser]
    serializer_class = QuestionImportPreviewUpdateSerializer
    permission_classes = [CanManageQuestion]

    def patch(self, request, batch_id=None):
        try:
            import_batch = ImportBatch.objects.get(
                id=batch_id,
                lecturer=request.user,
                status='pending'
            )
        except ImportBatch.DoesNotExist:
            return Response(
                {'detail': 'Import batch not found or not available for editing.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if import_batch.is_expired:
            import_batch.status = 'expired'
            import_batch.save()
            return Response(
                {'detail': 'Import batch has expired.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Validate corrected questions using the same rules
        questions_data = serializer.validated_data.get('questions', [])

        # Re-validate each question
        valid_questions = []
        errors = []
        seen_keys = set()

        # Check for existing questions in database (same subject)
        existing_questions = set(
            Question.objects.filter(subject=import_batch.subject, is_active=True)
            .values_list('question_text', 'question_type')
        )
        existing_questions = {(text.strip().lower(), qtype) for text, qtype in existing_questions}

        for idx, q_data in enumerate(questions_data):
            question_text = q_data.get('question_text', '').strip()
            question_type = q_data.get('question_type', '')
            options = q_data.get('options', {})
            correct_answers = q_data.get('correct_answers', [])
            marks = q_data.get('marks')
            topic = q_data.get('topic', '')
            difficulty = q_data.get('difficulty', '')

            q_errors = []
            block_num = idx + 1

            # Validate question text
            if not question_text:
                q_errors.append({'block': block_num, 'field': 'QUESTION', 'message': 'Question text is required'})

            # Validate question type
            if question_type not in ['MCQ', 'TRUE_FALSE', 'MULTIPLE_SELECT']:
                q_errors.append({'block': block_num, 'field': 'TYPE', 'message': f'Invalid question type: {question_type}'})
            else:
                # Type-specific validation
                if question_type == 'MCQ':
                    if len(options) < 2:
                        q_errors.append({'block': block_num, 'field': 'options', 'message': 'MCQ must have at least two options'})
                    if len(correct_answers) != 1:
                        q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': 'MCQ must have exactly one correct answer'})
                    elif correct_answers[0] not in options:
                        q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': f'Correct answer "{correct_answers[0]}" not found in options'})
                elif question_type == 'TRUE_FALSE':
                    if len(correct_answers) != 1:
                        q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': 'True/False must have exactly one correct answer'})
                    elif correct_answers[0] not in ['TRUE', 'FALSE']:
                        q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': f'True/False answer must be TRUE or FALSE, got: {correct_answers[0]}'})
                elif question_type == 'MULTIPLE_SELECT':
                    if len(options) < 2:
                        q_errors.append({'block': block_num, 'field': 'options', 'message': 'Multiple Select must have at least two options'})
                    if len(correct_answers) < 1:
                        q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': 'Multiple Select must have at least one correct answer'})
                    for correct in correct_answers:
                        if correct not in options:
                            q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': f'Correct answer "{correct}" not found in options'})

            # Validate marks
            if marks is None:
                q_errors.append({'block': block_num, 'field': 'MARK', 'message': 'Marks is required'})
            else:
                try:
                    marks_val = float(marks)
                    if marks_val <= 0:
                        q_errors.append({'block': block_num, 'field': 'MARK', 'message': 'Marks must be greater than zero'})
                except (ValueError, TypeError):
                    q_errors.append({'block': block_num, 'field': 'MARK', 'message': 'Invalid marks value'})

            # Validate difficulty
            if difficulty and difficulty not in ['EASY', 'MEDIUM', 'HARD']:
                q_errors.append({'block': block_num, 'field': 'DIFFICULTY', 'message': f'Invalid difficulty: {difficulty}. Must be one of: EASY, MEDIUM, HARD'})

            # Check duplicates within batch
            key = (question_text.lower(), question_type)
            is_duplicate_in_batch = key in seen_keys
            is_duplicate_in_db = key in existing_questions
            is_duplicate = is_duplicate_in_batch or is_duplicate_in_db
            seen_keys.add(key)

            if not q_errors and not is_duplicate:
                valid_questions.append({
                    'block_number': block_num,
                    'question_text': question_text,
                    'question_type': question_type,
                    'options': options,
                    'correct_answers': correct_answers,
                    'marks': str(marks),
                    'topic': topic,
                    'difficulty': difficulty,
                    'is_valid': True,
                    'is_duplicate': False,
                    'errors': []
                })
            else:
                if is_duplicate:
                    q_errors.append({'block': block_num, 'field': 'duplicate', 'message': 'Duplicate question detected'})
                valid_questions.append({
                    'block_number': block_num,
                    'question_text': question_text,
                    'question_type': question_type,
                    'options': options,
                    'correct_answers': correct_answers,
                    'marks': str(marks),
                    'topic': topic,
                    'difficulty': difficulty,
                    'is_valid': len(q_errors) == 0 and not is_duplicate,
                    'is_duplicate': is_duplicate,
                    'errors': q_errors
                })
                errors.extend(q_errors)

        # Update preview data
        valid_count = len([q for q in valid_questions if q['is_valid']])
        invalid_count = len([q for q in valid_questions if not q['is_valid']])
        duplicate_count = len([q for q in valid_questions if q['is_duplicate']])

        import_batch.preview_data = {
            'questions': valid_questions,
            'source_content': import_batch.preview_data.get('source_content', '')
        }
        import_batch.valid_questions = valid_count
        import_batch.invalid_questions = invalid_count
        import_batch.duplicate_questions = duplicate_count
        import_batch.save()

        response_serializer = ImportBatchPreviewSerializer(import_batch)
        
        # Return 400 if there are invalid questions (validation failed)
        if invalid_count > 0:
            return Response(response_serializer.data, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(response_serializer.data, status=status.HTTP_200_OK)


class QuestionImportConfirmView(generics.GenericAPIView):
    """
    Confirm and save the imported questions.
    Secure confirmation with select_for_update, revalidation, and duplicate checks.
    """
    serializer_class = ImportBatchConfirmSerializer
    permission_classes = [CanManageQuestion]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        import_batch_id = serializer.validated_data['import_batch_id']

        # Use select_for_update to lock the batch and prevent concurrent confirmation
        with transaction.atomic():
            try:
                import_batch = ImportBatch.objects.select_for_update().get(
                    id=import_batch_id,
                    lecturer=request.user,
                )
            except ImportBatch.DoesNotExist:
                return Response(
                    {'detail': 'Import batch not found.'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Verify institution match
            if import_batch.institution != request.user.profile.institution:
                return Response(
                    {'detail': 'Import batch does not belong to your institution.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Only pending batches can be confirmed
            if import_batch.status != 'pending':
                return Response(
                    {'detail': 'Import batch not found or not available for confirmation.'},
                    status=status.HTTP_404_NOT_FOUND
                )

            if import_batch.is_expired:
                import_batch.status = 'expired'
                import_batch.save()
                return Response(
                    {'detail': 'Import batch has expired.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Lock the subject row to prevent concurrent imports from bypassing duplicate checks
            subject = Subject.objects.select_for_update().get(id=import_batch.subject.id)

            # Revalidate every question in the stored preview data
            preview_data = import_batch.preview_data or {}
            questions_data = preview_data.get('questions', [])

            valid_questions = []
            all_errors = []
            seen_keys = set()

            # Check for existing questions in database (same subject) - recheck at confirmation time
            existing_questions = set(
                Question.objects.filter(subject=subject, is_active=True)
                .values_list('question_text', 'question_type')
            )
            existing_questions = {(text.strip().lower(), qtype) for text, qtype in existing_questions}

            for idx, q_data in enumerate(questions_data):
                question_text = q_data.get('question_text', '').strip()
                question_type = q_data.get('question_type', '')
                options = q_data.get('options', {})
                correct_answers = q_data.get('correct_answers', [])
                marks = q_data.get('marks')
                topic = q_data.get('topic', '')
                difficulty = q_data.get('difficulty', '')

                q_errors = []
                block_num = q_data.get('block_number', idx + 1)

                # Validate question text
                if not question_text:
                    q_errors.append({'block': block_num, 'field': 'QUESTION', 'message': 'Question text is required'})

                # Validate question type
                if question_type not in ['MCQ', 'TRUE_FALSE', 'MULTIPLE_SELECT']:
                    q_errors.append({'block': block_num, 'field': 'TYPE', 'message': f'Invalid question type: {question_type}'})
                else:
                    # Type-specific validation (same as model validation)
                    if question_type == 'MCQ':
                        if len(options) < 2:
                            q_errors.append({'block': block_num, 'field': 'options', 'message': 'MCQ must have at least two options'})
                        if len(correct_answers) != 1:
                            q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': 'MCQ must have exactly one correct answer'})
                        elif correct_answers[0] not in options:
                            q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': f'Correct answer "{correct_answers[0]}" not found in options'})
                    elif question_type == 'TRUE_FALSE':
                        if len(correct_answers) != 1:
                            q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': 'True/False must have exactly one correct answer'})
                        elif correct_answers[0] not in ['TRUE', 'FALSE']:
                            q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': f'True/False answer must be TRUE or FALSE, got: {correct_answers[0]}'})
                    elif question_type == 'MULTIPLE_SELECT':
                        if len(options) < 2:
                            q_errors.append({'block': block_num, 'field': 'options', 'message': 'Multiple Select must have at least two options'})
                        if len(correct_answers) < 1:
                            q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': 'Multiple Select must have at least one correct answer'})
                        for correct in correct_answers:
                            if correct not in options:
                                q_errors.append({'block': block_num, 'field': 'ANSWER', 'message': f'Correct answer "{correct}" not found in options'})

                # Validate marks
                if marks is None:
                    q_errors.append({'block': block_num, 'field': 'MARK', 'message': 'Marks is required'})
                else:
                    try:
                        marks_val = float(marks)
                        if marks_val <= 0:
                            q_errors.append({'block': block_num, 'field': 'MARK', 'message': 'Marks must be greater than zero'})
                    except (ValueError, TypeError):
                        q_errors.append({'block': block_num, 'field': 'MARK', 'message': 'Invalid marks value'})

                # Validate difficulty
                if difficulty and difficulty not in ['EASY', 'MEDIUM', 'HARD']:
                    q_errors.append({'block': block_num, 'field': 'DIFFICULTY', 'message': f'Invalid difficulty: {difficulty}. Must be one of: EASY, MEDIUM, HARD'})

                # Check duplicates within batch
                key = (question_text.lower(), question_type)
                is_duplicate_in_batch = key in seen_keys
                is_duplicate_in_db = key in existing_questions
                is_duplicate = is_duplicate_in_batch or is_duplicate_in_db
                seen_keys.add(key)

                if q_errors:
                    all_errors.extend(q_errors)

                if not q_errors and not is_duplicate:
                    valid_questions.append({
                        'question_text': question_text,
                        'question_type': question_type,
                        'options': options,
                        'correct_answers': correct_answers,
                        'marks': marks,
                        'topic': topic,
                        'difficulty': difficulty,
                    })
                else:
                    if is_duplicate:
                        all_errors.append({'block': block_num, 'field': 'duplicate', 'message': 'Duplicate question detected'})

            if all_errors:
                return Response(
                    {'detail': 'Validation failed', 'errors': all_errors},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not valid_questions:
                return Response(
                    {'detail': 'No valid questions to import.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Bulk create questions atomically
            created_questions = []
            for q_data in valid_questions:
                question = Question.objects.create(
                    institution=import_batch.institution,
                    subject=import_batch.subject,
                    lecturer=request.user,
                    question_text=q_data['question_text'],
                    question_type=q_data['question_type'],
                    options=q_data['options'],
                    correct_answers=q_data['correct_answers'],
                    marks=q_data['marks'],
                    topic=q_data['topic'],
                    difficulty=q_data['difficulty'],
                    is_active=True
                )
                created_questions.append(question)

            # Update import batch
            import_batch.status = 'confirmed'
            import_batch.confirmed_at = timezone.now()
            import_batch.save()

        response_serializer = QuestionSerializer(created_questions, many=True)
        return Response({
            'detail': f'Successfully imported {len(created_questions)} questions.',
            'questions': response_serializer.data
        }, status=status.HTTP_201_CREATED)


class QuestionImportCancelView(generics.GenericAPIView):
    """
    Cancel a pending import batch.
    """
    serializer_class = ImportBatchConfirmSerializer
    permission_classes = [CanManageQuestion]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        import_batch_id = serializer.validated_data['import_batch_id']

        try:
            import_batch = ImportBatch.objects.get(
                id=import_batch_id,
                lecturer=request.user,
                status='pending'
            )
        except ImportBatch.DoesNotExist:
            return Response(
                {'detail': 'Import batch not found or not available for cancellation.'},
                status=status.HTTP_404_NOT_FOUND
            )

        import_batch.status = 'cancelled'
        import_batch.save()

        return Response({'detail': 'Import cancelled.'}, status=status.HTTP_200_OK)


class QuestionImportHistoryView(generics.ListAPIView):
    """
    List import history for the current user.
    Lecturers see their own batches; Admins see all batches in their institution.
    """
    serializer_class = ImportBatchPreviewSerializer
    permission_classes = [CanManageQuestion]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'ADMIN'):
            if hasattr(user, 'profile'):
                return ImportBatch.objects.filter(institution=user.profile.institution)
            return ImportBatch.objects.all()
        return ImportBatch.objects.filter(lecturer=user)