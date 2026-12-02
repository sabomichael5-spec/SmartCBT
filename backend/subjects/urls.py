from django.urls import path
from subjects.views import (
    SubjectListCreateView,
    SubjectDetailView,
    SubjectDeactivateView,
)

urlpatterns = [
    path('', SubjectListCreateView.as_view(), name='subject-list-create'),
    path('<int:pk>/', SubjectDetailView.as_view(), name='subject-detail'),
    path('<int:pk>/deactivate/', SubjectDeactivateView.as_view(), name='subject-deactivate'),
]