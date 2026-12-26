from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import web_views
from .views import InternshipRequestViewSet, StudentProfileViewSet

router = DefaultRouter()
router.register(r'students', StudentProfileViewSet, basename='student')
router.register(r'requests', InternshipRequestViewSet, basename='internship-request')

urlpatterns = [
    path('requests/profile/', web_views.edit_profile, name='student-profile'),
    path('requests/new/', web_views.create_request, name='request-create'),
    path('requests/<int:pk>/decide/', web_views.decide_request, name='request-decide'),
    path('api/v1/', include(router.urls)),
]
