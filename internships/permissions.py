from rest_framework import permissions


class IsReviewer(permissions.BasePermission):
    """Only lecturers and admins can approve or reject requests."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('Lecturer', 'Admin')
