from django.urls import path
from students.views import (
    StudentListCreateView,
    StudentDetailView,
    StudentArchiveView,
    StudentImportTemplateView,
    StudentImportPreviewView,
    StudentImportConfirmView,
    StudentImportCancelView,
    StudentImportErrorReportView,
)

urlpatterns = [
    path('', StudentListCreateView.as_view(), name='student-list-create'),
    path('<int:pk>/', StudentDetailView.as_view(), name='student-detail'),
    path('<int:pk>/archive/', StudentArchiveView.as_view(), name='student-archive'),
    path('import/template/', StudentImportTemplateView.as_view(), name='student-import-template'),
    path('import/preview/', StudentImportPreviewView.as_view(), name='student-import-preview'),
    path('import/confirm/', StudentImportConfirmView.as_view(), name='student-import-confirm'),
    path('import/cancel/', StudentImportCancelView.as_view(), name='student-import-cancel'),
    path('import/error-report/<uuid:batch_id>/', StudentImportErrorReportView.as_view(), name='student-import-error-report'),
]