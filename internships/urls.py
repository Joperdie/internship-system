from django.urls import path

from . import web_views

urlpatterns = [
    path('requests/profile/', web_views.edit_profile, name='student-profile'),
    path('requests/new/', web_views.create_request, name='request-create'),
    path('requests/<int:pk>/decide/', web_views.decide_request, name='request-decide'),
]
