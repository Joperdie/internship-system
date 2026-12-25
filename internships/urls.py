from django.urls import path

from . import web_views
from .views import InternshipRequestDetailView, InternshipRequestListCreateView

urlpatterns = [
    path('requests/new/', web_views.create_request, name='request-create'),
    path('requests/<int:pk>/decide/', web_views.decide_request, name='request-decide'),
    path('api/v1/internships/', InternshipRequestListCreateView.as_view(), name='internship-list-create'),
    path('api/v1/internships/<int:pk>/', InternshipRequestDetailView.as_view(), name='internship-detail'),
]
