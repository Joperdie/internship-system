from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from .models import InternshipRequest

DATES = {'start_date': '2027-01-10', 'end_date': '2027-04-10'}


def make_user(name, role):
    user = get_user_model().objects.create_user(name, email=f'{name}@example.com', password='pass-12345')
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


class RequestPageTests(TestCase):
    def setUp(self):
        self.student = make_user('student', 'Student')
        self.lecturer = make_user('lecturer', 'Lecturer')

    def test_student_creates_and_lecturer_approves(self):
        self.client.force_login(self.student)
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
        InternshipRequest.objects.create(student=make_user('other', 'Student'), company_name='Secret Co',
                                         position='Dev', **DATES)
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get('/dashboard/'), 'Secret Co')
