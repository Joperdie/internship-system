from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from internships.models import StudentProfile


class Command(BaseCommand):
    help = "Create the Student/Lecturer/Admin groups and, with --password, one demo user for each."

    def add_arguments(self, parser):
        parser.add_argument('--password', help="Password for the local demo accounts")

    def handle(self, *args, password=None, **options):
        for role in ('Student', 'Lecturer', 'Admin'):
            group, _ = Group.objects.get_or_create(name=role)
            if not password:
                continue
            username = f"demo_{role.lower()}"
            user, _ = get_user_model().objects.get_or_create(
                username=username,
                defaults={'email': f"{username}@example.com", 'faculty': 'Information Technology',
                          'first_name': 'Demo', 'last_name': role},
            )
            if role == 'Student':
                user.student_id = 'DEMO000001'
            if role == 'Admin':
                # Full access to /admin/, as the Admin role requires
                user.is_staff = user.is_superuser = True
            user.set_password(password)
            user.save()
            user.groups.set([group])
            if role == 'Student':
                StudentProfile.objects.get_or_create(
                    user=user, defaults={'student_id': user.student_id, 'gpa': '3.25',
                                         'major': 'Information Technology'})
            self.stdout.write(f"{username} -> {role}")
        self.stdout.write(self.style.SUCCESS("Groups ready: Student, Lecturer, Admin"))
