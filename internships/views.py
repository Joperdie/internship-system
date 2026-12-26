"""REST API views. The HTML pages are in web_views.py."""
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import InternshipRequest, StudentProfile
from .permissions import IsReviewer
from .serializers import InternshipRequestSerializer, StudentProfileSerializer


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user')
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # A profile always belongs to the logged-in user, who can have only one.
        if StudentProfile.objects.filter(user=self.request.user).exists():
            raise serializers.ValidationError("You already have a student profile.")
        serializer.save(user=self.request.user)


class InternshipRequestViewSet(viewsets.ModelViewSet):
    queryset = InternshipRequest.objects.select_related('student__user')
    serializer_class = InternshipRequestSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['status']           # ?status=APPROVED
    search_fields = ['company_name']        # ?search=TechCorp

    @action(detail=True, methods=['post'], url_path='approve', permission_classes=[IsReviewer])
    def approve_request(self, request, pk=None):
        return self.set_status('APPROVED', "Internship request successfully approved.")

    @action(detail=True, methods=['post'], url_path='reject', permission_classes=[IsReviewer])
    def reject_request(self, request, pk=None):
        return self.set_status('REJECTED', "Internship request successfully rejected.")

    def set_status(self, new_status, message):
        internship_req = self.get_object()
        internship_req.status = new_status
        internship_req.save(update_fields=['status'])
        serializer = self.get_serializer(internship_req)
        return Response({"message": message, "data": serializer.data}, status=status.HTTP_200_OK)
