from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    QuestionViewSet,
    QuestionImportPreviewView,
    QuestionImportPreviewUpdateView,
    QuestionImportConfirmView,
    QuestionImportCancelView,
    QuestionImportHistoryView
)

router = DefaultRouter()
router.register(r'', QuestionViewSet, basename='question')

urlpatterns = [
    path('', include(router.urls)),
    path('import/preview/', QuestionImportPreviewView.as_view(), name='question-import-preview'),
    path('import/preview/<uuid:batch_id>/', QuestionImportPreviewUpdateView.as_view(), name='question-import-preview-update'),
    path('import/confirm/', QuestionImportConfirmView.as_view(), name='question-import-confirm'),
    path('import/cancel/', QuestionImportCancelView.as_view(), name='question-import-cancel'),
    path('import/history/', QuestionImportHistoryView.as_view(), name='question-import-history'),
]