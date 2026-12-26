from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from rest_framework.test import APITestCase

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


class ApiTests(APITestCase):
    url = '/api/v1/requests/'

    def setUp(self):
        self.student = make_student('student', 'S1')
        self.lecturer = make_user('lecturer', 'Lecturer')
        self.payload = {'student': self.student.pk, 'company_name': 'TechCorp', 'position': 'Dev', **DATES}
        self.client.force_authenticate(self.student.user)

    def create(self, **changes):
        return self.client.post(self.url, {**self.payload, **changes}, format='json')

    def test_crud_cycle(self):
        created = self.create()
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data['student_detail']['student_id'], 'S1')
        self.assertEqual(created.data['status'], 'PENDING')
        detail = f"{self.url}{created.data['id']}/"
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertEqual(self.client.put(detail, {**self.payload, 'position': 'QA'}, format='json').data['position'], 'QA')
        self.assertEqual(self.client.patch(detail, {'position': 'PM'}, format='json').data['position'], 'PM')
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_end_date_must_be_after_start_date(self):
        response = self.create(end_date=DATES['start_date'])
        self.assertEqual(response.status_code, 400)
        self.assertIn('end_date', response.data)
        detail = f"{self.url}{self.create().data['id']}/"
        self.assertEqual(self.client.patch(detail, {'end_date': '2020-01-01'}, format='json').status_code, 400)

    def test_status_cannot_be_set_by_client(self):
        self.assertEqual(self.create(status='APPROVED').data['status'], 'PENDING')

    def test_only_reviewers_approve_and_reject(self):
        detail = f"{self.url}{self.create().data['id']}/"
        self.assertEqual(self.client.post(detail + 'approve/').status_code, 403)
        self.client.force_authenticate(self.lecturer)
        response = self.client.post(detail + 'approve/')
        self.assertEqual((response.status_code, response.data['data']['status']), (200, 'APPROVED'))
        self.assertEqual(self.client.post(detail + 'reject/').data['data']['status'], 'REJECTED')

    def test_list_has_no_n_plus_one(self):
        for company in 'ABC':
            self.create(company_name=company)
        with self.assertNumQueries(1):
            self.assertEqual(len(self.client.get(self.url).data), 3)

    def test_student_profile_create(self):
        new = make_user('new', 'Student')
        self.client.force_authenticate(new)
        data = {'student_id': 'S9', 'gpa': '1.99', 'major': 'IT'}
        self.assertEqual(self.client.post('/api/v1/students/', data).status_code, 400)
        self.assertEqual(self.client.post('/api/v1/students/', {**data, 'gpa': '2.00'}).status_code, 201)
        self.assertEqual(new.student_profile.student_id, 'S9')
        self.assertEqual(self.client.post('/api/v1/students/', {**data, 'student_id': 'S10'}).status_code, 400)

    def test_login_required(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get(self.url).status_code, (401, 403))

    def test_nested_detail_creates_profile(self):
        new = make_user('new', 'Student')
        self.client.force_authenticate(new)
        payload = {'company_name': 'TechCorp', 'position': 'Dev', **DATES}
        self.assertEqual(self.client.post(self.url, payload, format='json').status_code, 400)
        payload['student_detail'] = {'student_id': 'S1', 'gpa': '3.10', 'major': 'IT'}
        taken = self.client.post(self.url, payload, format='json')
        self.assertEqual((taken.status_code, list(taken.data)), (400, ['student_detail']))
        payload['student_detail']['student_id'] = 'S7'
        self.assertEqual(self.client.post(self.url, payload, format='json').status_code, 201)
        self.assertEqual(new.student_profile.internship_requests.count(), 1)

    def test_nested_detail_updates_profile(self):
        detail = f"{self.url}{self.create().data['id']}/"
        response = self.client.patch(detail, {'student_detail': {'student_id': 'S1', 'gpa': '3.90'}}, format='json')
        self.assertEqual((response.status_code, response.data['student_detail']['gpa']), (200, '3.90'))
        self.student.refresh_from_db()
        self.assertEqual((str(self.student.gpa), self.student.major), ('3.90', 'IT'))
        low = self.client.patch(detail, {'student_detail': {'gpa': '1.00'}}, format='json')
        self.assertEqual(low.status_code, 400)

    def test_cannot_use_another_students_profile(self):
        other = make_student('other', 'S2')
        self.assertEqual(self.create(student=other.pk).status_code, 400)

    def test_filter_and_search(self):
        self.create()
        self.create(company_name='DataWorks')
        InternshipRequest.objects.filter(company_name='DataWorks').update(status='APPROVED')

        def companies(**params):
            return [item['company_name'] for item in self.client.get(self.url, params).data]
        self.assertEqual(companies(status='APPROVED'), ['DataWorks'])
        self.assertEqual(companies(search='techcorp'), ['TechCorp'])
        self.assertEqual(companies(search='techcorp', status='APPROVED'), [])

    def test_students_edit_only_their_own_records(self):
        detail = f"{self.url}{self.create().data['id']}/"
        profile = f'/api/v1/students/{self.student.pk}/'
        for user in (make_student('other', 'S2').user, self.lecturer):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(detail).status_code, 200)
            self.assertEqual(self.client.patch(detail, {'position': 'X'}).status_code, 403)
            self.assertEqual(self.client.delete(detail).status_code, 403)
            self.assertEqual(self.client.patch(profile, {'major': 'X'}).status_code, 403)
        self.assertEqual(self.create().status_code, 403)  # still the lecturer
        self.client.force_authenticate(make_user('boss', 'Admin'))
        self.assertEqual(self.client.patch(detail, {'position': 'X'}).status_code, 200)
