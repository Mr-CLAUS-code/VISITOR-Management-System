"""
Tests for authentication, registration, and role-based access control.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import UserProfile


class AccountsAuthAndRBACTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='sec_admin',
            email='admin@example.com',
            password='StrongPass!123',
        )
        self.admin_user.profile.role = UserProfile.ROLE_ADMIN
        self.admin_user.profile.save()

        self.standard_user = User.objects.create_user(
            username='desk_user',
            email='user@example.com',
            password='StrongPass!123',
        )

    def test_registration_creates_standard_user_profile(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'new_reception',
                'first_name': 'Maya',
                'last_name': 'Rao',
                'email': 'maya@example.com',
                'department': 'Main Gate',
                'phone': '+91 98765 43210',
                'password1': 'ComplexPass#99',
                'password2': 'ComplexPass#99',
            },
        )
        self.assertRedirects(response, reverse('visitors:dashboard'))
        created = User.objects.get(username='new_reception')
        self.assertEqual(created.profile.role, UserProfile.ROLE_USER)
        self.assertFalse(created.profile.is_admin)

    def test_unauthenticated_user_redirected_from_protected_routes(self):
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_standard_user_gets_403_on_admin_user_management(self):
        self.client.force_login(self.standard_user)
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'Access Denied', status_code=403)

    def test_admin_can_access_and_update_user_role(self):
        self.client.force_login(self.admin_user)
        list_resp = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(list_resp.status_code, 200)

        edit_resp = self.client.post(
            reverse('accounts:user_role_edit', args=[self.standard_user.pk]),
            {
                'role': UserProfile.ROLE_ADMIN,
                'department': 'Security HQ',
                'phone': '9876543210',
                'is_active': True,
            },
        )
        self.assertRedirects(edit_resp, reverse('accounts:user_list'))
        self.standard_user.profile.refresh_from_db()
        self.assertEqual(self.standard_user.profile.role, UserProfile.ROLE_ADMIN)
