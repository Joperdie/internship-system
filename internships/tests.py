from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from .models import InternshipRequest, StudentProfile

DATES = {'start_date': '2027-01-10', 'end_date': '2027-04-10'}


def make_user(name, role):
    user = get_user_model().objects.create_user(name, email=f'{name}@example.com', password='pass-12345')
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


def make_student(name, student_id):
    return StudentProfile.objects.create(user=make_user(name, 'Student'), student_id=student_id,
                                         gpa='3.00', major='IT')


class RequestPageTests(TestCase):
    def setUp(self):
        self.student = make_student('student', 'S1')
        self.lecturer = make_user('lecturer', 'Lecturer')

    def test_student_creates_and_lecturer_approves(self):
        self.client.force_login(self.student.user)
        self.client.post('/requests/new/', {'company_name': 'Acme', 'position': 'Dev', **DATES})
        item = InternshipRequest.objects.get()
        self.assertEqual((item.student, item.status), (self.student, 'PENDING'))
        self.assertEqual(self.client.post(f'/requests/{item.pk}/decide/', {'decision': 'APPROVED'}).status_code, 403)

        self.client.force_login(self.lecturer)
        self.assertEqual(self.client.get('/requests/new/').status_code, 403)
        self.assertContains(self.client.get('/dashboard/'), 'Acme')
        self.client.post(f'/requests/{item.pk}/decide/', {'decision': 'APPROVED'})
        item.refresh_from_db()
        self.assertEqual(item.status, 'APPROVED')

    def test_student_sees_only_own_requests(self):
        InternshipRequest.objects.create(student=make_student('other', 'S2'), company_name='Secret Co',
                                         position='Dev', **DATES)
        self.client.force_login(self.student.user)
        self.assertNotContains(self.client.get('/dashboard/'), 'Secret Co')

    def test_profile_is_required_first(self):
        self.client.force_login(make_user('new', 'Student'))
        self.assertRedirects(self.client.get('/requests/new/'), '/requests/profile/')
        data = {'student_id': 'S9', 'major': 'IT', 'gpa': '1.50'}
        self.assertContains(self.client.post('/requests/profile/', data), 'at least 2.00')
        self.assertRedirects(self.client.post('/requests/profile/', {**data, 'gpa': '2.00'}), '/requests/new/')


class MigrationTests(TransactionTestCase):
    def test_existing_requests_get_a_profile(self):
        old, new = [('internships', '0001_initial')], [('internships', '0002_studentprofile')]
        executor = MigrationExecutor(connection)
        executor.migrate(old)
        apps = executor.loader.project_state(old + [('accounts', '0001_initial')]).apps
        user = apps.get_model('accounts', 'CustomUser').objects.create(username='old', student_id='OLD1')
        for company in ('A', 'B'):
            apps.get_model('internships', 'InternshipRequest').objects.create(
                student=user, company_name=company, position='Dev', **DATES)
        executor = MigrationExecutor(connection)
        executor.migrate(new)
        profile = StudentProfile.objects.get()
        self.assertEqual((profile.student_id, profile.user.username), ('OLD1', 'old'))
        self.assertEqual(profile.internship_requests.count(), 2)
