import uuid
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from accounts.permissions import IsAdminUser, IsSameInstitution
from students.models import Student
from students.import_models import ImportBatch
from students.serializers import (
    StudentSerializer,
    StudentCreateSerializer,
    StudentUpdateSerializer
)
from students.import_serializers import (
    ImportPreviewRowSerializer,
    ImportPreviewResponseSerializer,
    ImportConfirmSerializer,
    ImportCancelSerializer
)
from students.permissions import IsLecturerOrAdmin, IsStudentLecturerOrAdmin, CanManageStudents


class StudentListCreateView(APIView):
    """
    GET /api/students/ - List students with search and filters
    POST /api/students/ - Create student (LECTURER only)
    """
    permission_classes = [IsAuthenticated, IsLecturerOrAdmin, IsSameInstitution]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), CanManageStudents(), IsSameInstitution()]
        return [IsAuthenticated(), IsLecturerOrAdmin(), IsSameInstitution()]

    def get(self, request):
        user_profile = request.user.profile
        queryset = Student.objects.select_related('institution', 'lecturer')

        if user_profile.role == 'ADMIN':
            queryset = queryset.filter(institution=user_profile.institution)
        else:
            queryset = queryset.filter(lecturer=request.user)

        # Apply search
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(full_name__icontains=search) | Q(matric_number__icontains=search)
            )

        # Apply filters
        department = request.query_params.get('department')
        if department:
            queryset = queryset.filter(department__icontains=department)

        level = request.query_params.get('level')
        if level:
            queryset = queryset.filter(level=level)

        academic_session = request.query_params.get('academic_session')
        if academic_session:
            queryset = queryset.filter(academic_session__icontains=academic_session)

        programme = request.query_params.get('programme')
        if programme:
            queryset = queryset.filter(programme__icontains=programme)

        campus = request.query_params.get('campus')
        if campus:
            queryset = queryset.filter(campus__icontains=campus)

        is_active = request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        else:
            # Default to active students only
            queryset = queryset.filter(is_active=True)

        # ADMIN can filter by lecturer
        lecturer_id = request.query_params.get('lecturer')
        if lecturer_id and user_profile.role == 'ADMIN':
            queryset = queryset.filter(lecturer_id=lecturer_id)

        serializer = StudentSerializer(queryset, many=True)
        return Response({
            'status': 'success',
            'count': queryset.count(),
            'students': serializer.data
        }, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = StudentCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        student = Student.objects.create(
            institution=request.user.profile.institution,
            lecturer=request.user,
            **serializer.validated_data
        )

        response_serializer = StudentSerializer(student)
        return Response({
            'status': 'success',
            'message': 'Student registered successfully.',
            'student': response_serializer.data
        }, status=status.HTTP_201_CREATED)


class StudentDetailView(APIView):
    """
    GET /api/students/<id>/ - Retrieve student
    PATCH /api/students/<id>/ - Partial update student
    PUT /api/students/<id>/ - Full update student
    """
    permission_classes = [IsAuthenticated, IsLecturerOrAdmin]

    def get_object(self, pk, user):
        try:
            student = Student.objects.select_related('institution', 'lecturer').get(pk=pk)
            user_profile = user.profile
            
            if user_profile.role == 'ADMIN':
                if student.institution_id != user_profile.institution_id:
                    return None
            elif user_profile.role == 'LECTURER':
                if student.lecturer_id != user.id:
                    return None
            else:
                return None
            
            return student
        except Student.DoesNotExist:
            return None

    def get(self, request, pk):
        student = self.get_object(pk, request.user)
        if not student:
            return Response({
                'status': 'error',
                'message': 'Student not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = StudentSerializer(student)
        return Response({
            'status': 'success',
            'student': serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        student = self.get_object(pk, request.user)
        if not student:
            return Response({
                'status': 'error',
                'message': 'Student not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = StudentUpdateSerializer(student, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        response_serializer = StudentSerializer(student)
        return Response({
            'status': 'success',
            'message': 'Student updated successfully.',
            'student': response_serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request, pk):
        student = self.get_object(pk, request.user)
        if not student:
            return Response({
                'status': 'error',
                'message': 'Student not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = StudentUpdateSerializer(student, data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        response_serializer = StudentSerializer(student)
        return Response({
            'status': 'success',
            'message': 'Student updated successfully.',
            'student': response_serializer.data
        }, status=status.HTTP_200_OK)


class StudentArchiveView(APIView):
    """
    PATCH /api/students/<id>/archive/ - Archive student (soft delete)
    """
    permission_classes = [IsAuthenticated, IsLecturerOrAdmin]

    def get_object(self, pk, user):
        try:
            student = Student.objects.select_related('institution', 'lecturer').get(pk=pk)
            user_profile = user.profile
            
            if user_profile.role == 'ADMIN':
                if student.institution_id != user_profile.institution_id:
                    return None
            elif user_profile.role == 'LECTURER':
                if student.lecturer_id != user.id:
                    return None
            else:
                return None
            
            return student
        except Student.DoesNotExist:
            return None

    def patch(self, request, pk):
        student = self.get_object(pk, request.user)
        if not student:
            return Response({
                'status': 'error',
                'message': 'Student not found.'
            }, status=status.HTTP_404_NOT_FOUND)

        student.is_active = False
        student.save(update_fields=['is_active', 'updated_at'])

        serializer = StudentSerializer(student)
        return Response({
            'status': 'success',
            'message': 'Student archived successfully.',
            'student': serializer.data
        }, status=status.HTTP_200_OK)


class StudentImportTemplateView(APIView):
    """
    GET /api/students/import/template/ - Download Excel template
    """
    permission_classes = [IsAuthenticated, CanManageStudents, IsSameInstitution]

    def get(self, request):
        wb = openpyxl.Workbook()
        
        # Main template sheet
        ws = wb.active
        ws.title = "Student Registration"
        
        # Headers
        headers = [
            ('Full Name', True),
            ('Matric Number', True),
            ('Department', True),
            ('Level', True),
            ('Programme', False),
            ('Academic Session', True),
            ('Campus', False),
        ]
        
        # Style for headers
        header_font = Font(bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for col_idx, (header, required) in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header + (" *" if required else ""))
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # Set column widths
        column_widths = [30, 20, 25, 12, 25, 20, 20]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        # Freeze header row
        ws.freeze_panes = "A2"
        
        # Add example row
        example_data = [
            "John Doe",
            "CSC2021001",
            "Computer Science",
            100,
            "B.Sc. Computer Science",
            "2026/2027",
            "Main Campus"
        ]
        for col_idx, value in enumerate(example_data, 1):
            cell = ws.cell(row=2, column=col_idx, value=value)
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")
        
        # Instructions sheet
        ws_instructions = wb.create_sheet("Instructions")
        
        instructions = [
            ("Student Registration Template", "title"),
            ("", "blank"),
            ("Instructions:", "heading"),
            ("1. Fill in the 'Student Registration' sheet with student details.", "normal"),
            ("2. Required fields (marked with *) must not be empty.", "normal"),
            ("3. Level must be one of: 100, 200, 300, 400, 500", "normal"),
            ("4. Matriculation numbers should be unique per lecturer.", "normal"),
            ("5. Do not modify the column headers.", "normal"),
            ("6. Delete the example row before importing.", "normal"),
            ("", "blank"),
            ("Valid Levels:", "heading"),
            ("- 100 Level", "normal"),
            ("- 200 Level", "normal"),
            ("- 300 Level", "normal"),
            ("- 400 Level", "normal"),
            ("- 500 Level", "normal"),
            ("", "blank"),
            ("Notes:", "heading"),
            ("- Lecturer and Institution are assigned automatically by the system.", "normal"),
            ("- Do not include Lecturer or Institution columns in the template.", "normal"),
            ("- The system will reject duplicate matriculation numbers within your records.", "normal"),
            ("- Another lecturer may have the same matriculation number independently.", "normal"),
        ]
        
        title_font = Font(bold=True, size=16, color="4472C4")
        heading_font = Font(bold=True, size=12, color="4472C4")
        normal_font = Font(size=11)
        
        for row_idx, (text, style) in enumerate(instructions, 1):
            cell = ws_instructions.cell(row=row_idx, column=1, value=text)
            if style == "title":
                cell.font = title_font
            elif style == "heading":
                cell.font = heading_font
            else:
                cell.font = normal_font
        
        ws_instructions.column_dimensions['A'].width = 80
        
        # Save to response
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="student_registration_template.xlsx"'
        wb.save(response)
        return response


class StudentImportPreviewView(APIView):
    """
    POST /api/students/import/preview/ - Preview Excel import
    """
    permission_classes = [IsAuthenticated, CanManageStudents, IsSameInstitution]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if 'file' not in request.FILES:
            return Response({
                'status': 'error',
                'message': 'No file provided.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        uploaded_file = request.FILES['file']
        
        # Validate file type
        if not uploaded_file.name.endswith('.xlsx'):
            return Response({
                'status': 'error',
                'message': 'Invalid file type. Please upload a .xlsx file.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate file size (max 10MB)
        if uploaded_file.size > 10 * 1024 * 1024:
            return Response({
                'status': 'error',
                'message': 'File size exceeds 10MB limit.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            wb = openpyxl.load_workbook(uploaded_file, data_only=True)
            ws = wb.active
        except Exception as e:
            return Response({
                'status': 'error',
                'message': f'Failed to parse workbook: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Expected headers
        expected_headers = [
            'full_name', 'matric_number', 'department', 'level',
            'programme', 'academic_session', 'campus'
        ]
        
        # Validate headers in first row
        actual_headers = []
        for cell in ws[1]:
            actual_headers.append(str(cell.value).strip().lower().replace(' ', '_').replace('*', '') if cell.value else '')
        
        # Check if we have the minimum required columns
        required_headers = ['full_name', 'matric_number', 'department', 'level', 'academic_session']
        for req in required_headers:
            if req not in actual_headers:
                return Response({
                    'status': 'error',
                    'message': f'Missing required column: {req}. Please use the official template.'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Map column indices
        col_map = {}
        for i, header in enumerate(actual_headers):
            if header in expected_headers:
                col_map[header] = i
        
        # Process rows
        valid_rows = []
        invalid_rows = []
        duplicate_in_file = set()
        existing_duplicates = 0
        seen_in_file = set()
        
        lecturer = request.user
        institution = lecturer.profile.institution
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not any(row):
                continue  # Skip empty rows
            
            # Extract data
            row_data = {}
            for field in expected_headers:
                if field in col_map and col_map[field] < len(row):
                    val = row[col_map[field]]
                    row_data[field] = str(val).strip() if val is not None else ''
                else:
                    row_data[field] = ''
            
            # Validate row
            errors = []
            
            # Required fields
            if not row_data.get('full_name'):
                errors.append("Full name is required")
            if not row_data.get('matric_number'):
                errors.append("Matriculation number is required")
            if not row_data.get('department'):
                errors.append("Department is required")
            if not row_data.get('academic_session'):
                errors.append("Academic session is required")
            
            # Level validation
            level_str = row_data.get('level', '')
            level = None
            if level_str:
                try:
                    level = int(level_str)
                    if level not in [100, 200, 300, 400, 500]:
                        errors.append(f"Invalid level: {level}. Must be 100, 200, 300, 400, or 500")
                except ValueError:
                    errors.append(f"Level must be a number: {level_str}")
            else:
                errors.append("Level is required")
            
            # Normalize matric number
            matric_raw = row_data.get('matric_number', '')
            matric_norm = matric_raw.strip().upper() if matric_raw else ''
            
            # Check duplicates within file
            if matric_norm:
                if matric_norm in seen_in_file:
                    duplicate_in_file.add(matric_norm)
                    errors.append(f"Duplicate matriculation number in file: {matric_norm}")
                else:
                    seen_in_file.add(matric_norm)
            
            # Check existing in database
            if matric_norm and not errors:
                if Student.objects.filter(
                    lecturer=lecturer,
                    matric_number__iexact=matric_norm
                ).exists():
                    existing_duplicates += 1
                    errors.append(f"Matriculation number already exists in your records: {matric_norm}")
            
            is_valid = len(errors) == 0
            
            preview_row = {
                'row_number': row_idx,
                'full_name': row_data.get('full_name', ''),
                'matric_number': matric_norm,
                'department': row_data.get('department', ''),
                'level': level if level else 0,
                'programme': row_data.get('programme', ''),
                'academic_session': row_data.get('academic_session', ''),
                'campus': row_data.get('campus', ''),
                'is_valid': is_valid,
                'errors': errors
            }
            
            if is_valid:
                valid_rows.append(preview_row)
            else:
                invalid_rows.append(preview_row)
        
        total_rows = len(valid_rows) + len(invalid_rows)
        duplicate_rows = len(duplicate_in_file)
        
        # Create import batch
        import_batch = ImportBatch.objects.create(
            lecturer=lecturer,
            institution=institution,
            file_name=uploaded_file.name,
            total_rows=total_rows,
            valid_rows=len(valid_rows),
            invalid_rows=len(invalid_rows),
            duplicate_rows=duplicate_rows,
            preview_data={
                'valid_rows': valid_rows,
                'invalid_rows': invalid_rows,
            }
        )
        
        return Response({
            'status': 'success',
            'batch_id': str(import_batch.id),
            'file_name': uploaded_file.name,
            'total_rows': total_rows,
            'valid_rows': len(valid_rows),
            'invalid_rows': len(invalid_rows),
            'duplicate_rows': duplicate_rows,
            'rows': valid_rows + invalid_rows
        }, status=status.HTTP_200_OK)


class StudentImportConfirmView(APIView):
    """
    POST /api/students/import/confirm/ - Confirm import
    """
    permission_classes = [IsAuthenticated, CanManageStudents, IsSameInstitution]

    def post(self, request):
        serializer = ImportConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        batch_id = serializer.validated_data['batch_id']
        
        try:
            import_batch = ImportBatch.objects.get(id=batch_id)
        except ImportBatch.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Import batch not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Verify ownership
        if import_batch.lecturer_id != request.user.id:
            return Response({
                'status': 'error',
                'message': 'Unauthorized: This import batch does not belong to you.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if import_batch.institution_id != request.user.profile.institution_id:
            return Response({
                'status': 'error',
                'message': 'Institution mismatch.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if not import_batch.can_confirm:
            return Response({
                'status': 'error',
                'message': f'Cannot confirm this batch. Status: {import_batch.status}.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Revalidate and import
        preview_data = import_batch.preview_data
        valid_rows = preview_data.get('valid_rows', [])
        
        if not valid_rows:
            return Response({
                'status': 'error',
                'message': 'No valid rows to import.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Recheck duplicates against current records
        lecturer = request.user
        institution = lecturer.profile.institution
        
        created_students = []
        failed_rows = []
        
        try:
            with transaction.atomic():
                for row in valid_rows:
                    matric_norm = row['matric_number']
                    
                    # Recheck duplicate
                    if Student.objects.filter(
                        lecturer=lecturer,
                        matric_number__iexact=matric_norm
                    ).exists():
                        failed_rows.append({
                            'row_number': row['row_number'],
                            'matric_number': matric_norm,
                            'error': 'Matriculation number already exists (may have been added since preview)'
                        })
                        continue
                    
                    student = Student.objects.create(
                        institution=institution,
                        lecturer=lecturer,
                        full_name=row['full_name'],
                        matric_number=matric_norm,
                        department=row['department'],
                        level=row['level'],
                        programme=row.get('programme', ''),
                        academic_session=row['academic_session'],
                        campus=row.get('campus', ''),
                        is_active=True,
                    )
                    created_students.append({
                        'id': student.id,
                        'matric_number': student.matric_number,
                        'full_name': student.full_name,
                    })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': f'Import failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Update batch status
        import_batch.status = 'confirmed'
        import_batch.confirmed_at = timezone.now()
        import_batch.save(update_fields=['status', 'confirmed_at'])
        
        return Response({
            'status': 'success',
            'message': f'Successfully imported {len(created_students)} students.',
            'imported': len(created_students),
            'failed': len(failed_rows),
            'students': created_students,
            'failures': failed_rows
        }, status=status.HTTP_200_OK)


class StudentImportCancelView(APIView):
    """
    POST /api/students/import/cancel/ - Cancel import
    """
    permission_classes = [IsAuthenticated, CanManageStudents, IsSameInstitution]

    def post(self, request):
        serializer = ImportCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        batch_id = serializer.validated_data['batch_id']
        
        try:
            import_batch = ImportBatch.objects.get(id=batch_id)
        except ImportBatch.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Import batch not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Verify ownership
        if import_batch.lecturer_id != request.user.id:
            return Response({
                'status': 'error',
                'message': 'Unauthorized: This import batch does not belong to you.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        if import_batch.status != 'pending':
            return Response({
                'status': 'error',
                'message': f'Cannot cancel batch with status: {import_batch.status}.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        import_batch.status = 'cancelled'
        import_batch.save(update_fields=['status'])
        
        return Response({
            'status': 'success',
            'message': 'Import batch cancelled successfully.'
        }, status=status.HTTP_200_OK)


class StudentImportErrorReportView(APIView):
    """
    GET /api/students/import/error-report/<batch_id>/ - Download error report
    """
    permission_classes = [IsAuthenticated, CanManageStudents, IsSameInstitution]

    def get(self, request, batch_id):
        try:
            import_batch = ImportBatch.objects.get(id=batch_id)
        except ImportBatch.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Import batch not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Verify ownership
        if import_batch.lecturer_id != request.user.id:
            return Response({
                'status': 'error',
                'message': 'Unauthorized.'
            }, status=status.HTTP_403_FORBIDDEN)
        
        preview_data = import_batch.preview_data
        invalid_rows = preview_data.get('invalid_rows', [])
        
        if not invalid_rows:
            return Response({
                'status': 'error',
                'message': 'No errors to report.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create error report workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Import Error Report"
        
        # Headers
        headers = [
            'Row Number', 'Full Name', 'Matric Number', 'Department',
            'Level', 'Programme', 'Academic Session', 'Campus',
            'Validation Error', 'Suggested Correction'
        ]
        
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        # Data rows
        for row_idx, row in enumerate(invalid_rows, 2):
            errors = row.get('errors', [])
            error_text = '; '.join(errors) if errors else 'Unknown error'
            
            # Generate suggested correction
            suggestion = self._generate_suggestion(row, errors)
            
            data = [
                row.get('row_number', ''),
                row.get('full_name', ''),
                row.get('matric_number', ''),
                row.get('department', ''),
                row.get('level', ''),
                row.get('programme', ''),
                row.get('academic_session', ''),
                row.get('campus', ''),
                error_text,
                suggestion
            ]
            
            for col_idx, value in enumerate(data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
                cell.alignment = Alignment(vertical="center", wrap_text=True)
        
        # Set column widths
        column_widths = [12, 25, 20, 25, 10, 25, 20, 20, 40, 40]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        
        ws.freeze_panes = "A2"
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="import_error_report_{batch_id}.xlsx"'
        wb.save(response)
        return response
    
    def _generate_suggestion(self, row, errors):
        suggestions = []
        for error in errors:
            if 'required' in error.lower():
                field = error.split(' ')[0]
                suggestions.append(f"Provide a value for {field}")
            elif 'level' in error.lower():
                suggestions.append("Use 100, 200, 300, 400, or 500")
            elif 'duplicate' in error.lower() or 'already exists' in error.lower():
                suggestions.append("Use a different matriculation number")
            elif 'invalid' in error.lower():
                suggestions.append("Check the value format")
        return '; '.join(suggestions) if suggestions else 'Review the row data'