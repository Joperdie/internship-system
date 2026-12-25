from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    student_id = models.CharField(max_length=10, blank=True, null=True)
    faculty = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.get_full_name() or 'User'})"

    @property
    def role(self):
        """Highest role held: Admin, Lecturer, Student, or None."""
        groups = {group.name for group in self.groups.all()}
        if self.is_superuser or 'Admin' in groups:
            return 'Admin'
        for name in ('Lecturer', 'Student'):
            if name in groups:
                return name
        return None
