from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import RegisterForm
from .models import Profile


class RegisterFormTests(TestCase):
    def registration_data(self, **overrides):
        data = {
            'username': 'easy-password-user',
            'email': '',
            'age': 24,
            'gender': 'Female',
            'password1': '123456',
            'password2': '123456',
        }
        data.update(overrides)
        return data

    def test_registration_accepts_blank_email_and_six_character_password(self):
        form = RegisterForm(data=self.registration_data())

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.email, '')

    def test_registration_rejects_passwords_shorter_than_six_characters(self):
        form = RegisterForm(data=self.registration_data(password1='12345', password2='12345'))

        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)

    def test_registration_accepts_age_zero_and_rejects_age_over_one_hundred(self):
        zero_age_form = RegisterForm(data=self.registration_data(age=0))
        over_limit_form = RegisterForm(data=self.registration_data(age=101))

        self.assertTrue(zero_age_form.is_valid(), zero_age_form.errors)
        self.assertFalse(over_limit_form.is_valid())
        self.assertIn('age', over_limit_form.errors)

    def test_optional_email_remains_unique_when_provided(self):
        User.objects.create_user(username='existing-user', email='taken@example.com')
        form = RegisterForm(data=self.registration_data(email='TAKEN@example.com'))

        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_registration_labels_show_required_and_optional_fields(self):
        response = self.client.get(reverse('register'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Required fields')
        self.assertContains(response, 'Optional')
        self.assertFalse(response.context['form']['email'].field.required)
        self.assertTrue(response.context['form']['username'].field.required)


class ProfilePageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='profile-member',
            password='OldPass!234',
            first_name='Different',
            email='member@example.com',
        )
        Profile.objects.create(user=self.user, fitness_goal='weight_loss')
        self.client.force_login(self.user)

    def test_profile_combines_account_fitness_preferences_and_password_sections(self):
        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        for text in ('Profile', 'Account', 'Fitness details', 'Preferences', 'Change password', 'profile-member'):
            with self.subTest(text=text):
                self.assertContains(response, text)
        self.assertContains(response, 'Weight Loss')
        self.assertContains(response, "root.dataset.theme = 'light';")
        self.assertContains(response, '<p class="static-value">Light</p>')
        self.assertNotContains(response, '>System</option>')
        self.assertNotContains(response, '>Dark</option>')
        self.assertContains(response, 'name="old_password"')
        self.assertNotContains(response, 'Different')

    def test_profile_details_are_saved(self):
        response = self.client.post(reverse('profile'), {
            'form_type': 'details',
            'email': 'updated@example.com',
            'age': '31',
            'gender': 'Female',
            'phone': '5550100',
            'target_weight': '68',
        })

        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(self.user.email, 'updated@example.com')
        self.assertEqual(profile.age, 31)
        self.assertEqual(profile.target_weight, 68)

    def test_password_change_keeps_the_user_authenticated(self):
        response = self.client.post(reverse('profile'), {
            'form_type': 'password',
            'old_password': 'OldPass!234',
            'new_password1': 'NewPass!678',
            'new_password2': 'NewPass!678',
        })

        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewPass!678'))
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)

    def test_old_settings_url_redirects_to_profile(self):
        response = self.client.get(reverse('settings'))

        self.assertRedirects(response, reverse('profile'))
