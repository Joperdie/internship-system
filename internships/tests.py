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


class ApiTests(TestCase):
    url = '/api/v1/internships/'
    payload = {'company_name': 'Acme', 'position': 'Dev', **DATES}

    def test_crud_cycle(self):
        self.assertEqual(self.client.get(self.url).json(), [])
        self.client.force_login(make_user('student', 'Student'))
        created = self.client.post(self.url, self.payload, content_type='application/json')
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()['student_username'], 'student')
        detail = f"{self.url}{created.json()['id']}/"
        self.assertEqual(self.client.get(detail).status_code, 200)
        updated = self.client.put(detail, {**self.payload, 'position': 'QA'}, content_type='application/json')
        self.assertEqual((updated.status_code, updated.json()['position']), (200, 'QA'))
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_invalid_and_forbidden_writes(self):
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)
        self.client.force_login(make_user('student', 'Student'))
        self.assertEqual(self.client.post(self.url, {}).status_code, 400)
        item = self.client.post(self.url, self.payload).json()
        self.client.force_login(make_user('other', 'Student'))
        self.assertEqual(self.client.delete(f"{self.url}{item['id']}/").status_code, 403)

    def test_nested_student(self):
        self.client.force_login(make_user('student', 'Student'))
        item = self.client.post(self.url, self.payload).json()
        self.assertEqual(item['student'], {'username': 'student', 'email': 'student@example.com', 'role': 'Student'})

    def test_status_filter(self):
        student = make_user('student', 'Student')
        for company, status in (('A', 'PENDING'), ('B', 'APPROVED')):
            InternshipRequest.objects.create(student=student, company_name=company, position='Dev',
                                             status=status, **DATES)
        items = self.client.get(self.url, {'status': 'APPROVED'}).json()
        self.assertEqual([item['company_name'] for item in items], ['B'])

    def test_start_date_must_be_before_end_date(self):
        self.client.force_login(make_user('student', 'Student'))
        same_day = {**self.payload, 'end_date': self.payload['start_date']}
        self.assertEqual(self.client.post(self.url, same_day).status_code, 400)
        item = self.client.post(self.url, self.payload).json()
        patched = self.client.patch(f"{self.url}{item['id']}/", {'end_date': '2026-01-01'},
                                    content_type='application/json')
        self.assertEqual(patched.status_code, 400)
