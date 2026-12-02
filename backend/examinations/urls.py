from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ExaminationViewSet,
    ExaminationQuestionViewSet,
    StudentExaminationViewSet,
    ExaminationAttemptViewSet,
    InstructorExaminationMonitorViewSet,
)

router = DefaultRouter()
router.register(r'', ExaminationViewSet, basename='examination')

question_router = DefaultRouter()
question_router.register(r'questions', ExaminationQuestionViewSet, basename='examination-question')

student_router = DefaultRouter()
student_router.register(r'', StudentExaminationViewSet, basename='student-examination')

attempt_router = DefaultRouter()
attempt_router.register(r'attempts', ExaminationAttemptViewSet, basename='examination-attempt')

monitor_router = DefaultRouter()
monitor_router.register(r'monitor', InstructorExaminationMonitorViewSet, basename='examination-monitor')

urlpatterns = [
    path('', include(router.urls)),
    path('<uuid:examination_pk>/', include(question_router.urls)),
    path('student/', include(student_router.urls)),
    path('<uuid:examination_pk>/', include(attempt_router.urls)),
    path('<uuid:examination_pk>/', include(monitor_router.urls)),
]