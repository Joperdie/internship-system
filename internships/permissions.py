from rest_framework import permissions


class IsReviewer(permissions.BasePermission):
    """Only lecturers and admins can approve or reject requests."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('Lecturer', 'Admin')


class IsStudentOrReadOnly(permissions.BasePermission):
    """Students create and edit only their own records; other logged-in users can only read.

    Admins keep full access, as defined for the Admin role in Lab 05.
    """

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.method in permissions.SAFE_METHODS or request.user.role in ('Student', 'Admin')

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS or request.user.role == 'Admin':
            return True
        profile = getattr(obj, 'student', obj)  # an InternshipRequest, or the StudentProfile itself
        return profile.user_id == request.user.pk
