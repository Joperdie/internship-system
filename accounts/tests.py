from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase


class AuthTests(TestCase):
    def user(self, name, role=None):
        user = get_user_model().objects.create_user(name, password='pass-12345')
        if role:
            user.groups.add(Group.objects.get_or_create(name=role)[0])
        return user

    def test_login_logout(self):
        self.user('sam')
        bad = self.client.post('/login/', {'username': 'sam', 'password': 'wrong'})
        self.assertContains(bad, 'Invalid username or password.')
        good = self.client.post('/login/', {'username': 'sam', 'password': 'pass-12345'})
        self.assertRedirects(good, '/dashboard/')
        self.client.get('/logout/')
        self.assertRedirects(self.client.get('/dashboard/'), '/login/?next=/dashboard/')

    def test_lecturer_page_is_role_protected(self):
        self.client.force_login(self.user('student', 'Student'))
        self.assertEqual(self.client.get('/lecturer/').status_code, 403)
        self.client.force_login(self.user('lecturer', 'Lecturer'))
        self.assertEqual(self.client.get('/lecturer/').status_code, 200)

    def test_profile_requires_login(self):
        self.assertRedirects(self.client.get('/profile/'), '/login/?next=/profile/')
        self.client.force_login(self.user('sam', 'Student'))
        self.assertContains(self.client.get('/profile/'), 'Student')

    def test_register_then_login(self):
        data = {'username': 'newbie', 'email': 'n@example.com', 'student_id': 'S1', 'faculty': 'IT',
                'password1': 'a-Long-pass-99', 'password2': 'a-Long-pass-99'}
        self.assertRedirects(self.client.post('/register/', data), '/login/')
        user = get_user_model().objects.get(username='newbie')
        self.assertEqual((user.student_id, user.faculty, user.role), ('S1', 'IT', 'Student'))
        self.assertTrue(self.client.login(username='newbie', password='a-Long-pass-99'))

    def test_dashboard_widget_depends_on_role(self):
        for role, widget in (('Student', 'My Requests'), ('Lecturer', 'Review Queue'), ('Admin', 'User Controls')):
            self.client.force_login(self.user(role.lower(), role))
            self.assertContains(self.client.get('/dashboard/'), widget)
