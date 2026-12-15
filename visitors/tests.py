"""
Tests for Visitor Management System models, CRUD, RBAC, validation, and search.
"""

from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import UserProfile
from visitors.models import Host, Visit, Visitor


class VisitorManagementSystemTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_officer',
            email='admin_vms@example.com',
            password='StrongPass!123',
        )
        self.admin.profile.role = UserProfile.ROLE_ADMIN
        self.admin.profile.save()

        self.user_a = User.objects.create_user(
            username='reception_a',
            email='rec_a@example.com',
            password='StrongPass!123',
        )
        self.user_b = User.objects.create_user(
            username='reception_b',
            email='rec_b@example.com',
            password='StrongPass!123',
        )

        self.host = Host.objects.create(
            full_name='Dr. Meera Krishnan',
            department='Computer Science',
            designation='Professor',
            email='meera@example.edu',
            phone='9845011223',
            office_location='Block A 302',
            is_active=True,
        )
        self.visitor = Visitor.objects.create(
            full_name='Rohan Deshmukh',
            phone='9811122334',
            email='rohan@acme.com',
            company='Acme Corp',
            id_proof_type=Visitor.ID_GOVERNMENT,
            id_proof_number='ID-9045-2211',
            created_by=self.user_a,
        )
        self.visit = Visit.objects.create(
            visitor=self.visitor,
            host=self.host,
            purpose='Project Review',
            visit_date=timezone.localdate(),
            badge_number='VMS-5001',
            status=Visit.STATUS_SCHEDULED,
            logged_by=self.user_a,
        )

    def test_public_home_page_renders_live_counts(self):
        response = self.client.get(reverse('visitors:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'GatePass Visitor Management System')

    def test_rbac_blocks_standard_user_from_admin_only_urls(self):
        self.client.force_login(self.user_a)
        restricted_urls = [
            reverse('visitors:host_create'),
            reverse('visitors:host_update', args=[self.host.pk]),
            reverse('visitors:host_delete', args=[self.host.pk]),
            reverse('visitors:visitor_update', args=[self.visitor.pk]),
            reverse('visitors:visitor_delete', args=[self.visitor.pk]),
            reverse('visitors:visit_delete', args=[self.visit.pk]),
        ]
        for url in restricted_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 403, f'Expected 403 for {url}')

    def test_user_cannot_edit_another_users_visit(self):
        self.client.force_login(self.user_b)
        resp = self.client.get(reverse('visitors:visit_update', args=[self.visit.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_creator_can_check_in_and_check_out_visit(self):
        self.client.force_login(self.user_a)
        in_resp = self.client.post(reverse('visitors:visit_check_in', args=[self.visit.pk]))
        self.assertRedirects(in_resp, reverse('visitors:visit_detail', args=[self.visit.pk]))
        self.visit.refresh_from_db()
        self.assertEqual(self.visit.status, Visit.STATUS_CHECKED_IN)
        self.assertIsNotNone(self.visit.check_in_time)

        out_resp = self.client.post(reverse('visitors:visit_check_out', args=[self.visit.pk]))
        self.assertRedirects(out_resp, reverse('visitors:visit_detail', args=[self.visit.pk]))
        self.visit.refresh_from_db()
        self.assertEqual(self.visit.status, Visit.STATUS_CHECKED_OUT)
        self.assertIsNotNone(self.visit.check_out_time)

    def test_visit_form_validates_checkout_after_checkin(self):
        self.client.force_login(self.admin)
        now = timezone.localtime()
        bad_out = (now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')
        good_in = now.strftime('%Y-%m-%dT%H:%M')

        resp = self.client.post(
            reverse('visitors:visit_create'),
            {
                'visitor': self.visitor.pk,
                'host': self.host.pk,
                'purpose': 'Security Briefing',
                'visit_date': timezone.localdate().isoformat(),
                'badge_number': 'VMS-5002',
                'status': Visit.STATUS_CHECKED_OUT,
                'check_in_time': good_in,
                'check_out_time': bad_out,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Check-out time must be later than the check-in time.')

    def test_search_and_filter_visits_and_visitors(self):
        self.client.force_login(self.user_a)
        resp = self.client.get(reverse('visitors:visit_list'), {'q': 'VMS-5001', 'status': 'scheduled'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Rohan Deshmukh')

        no_match = self.client.get(reverse('visitors:visit_list'), {'q': 'VMS-5001', 'status': 'checked_out'})
        self.assertEqual(no_match.status_code, 200)
        self.assertNotContains(no_match, 'Rohan Deshmukh')

        visitor_resp = self.client.get(reverse('visitors:visitor_list'), {'q': 'Acme'})
        self.assertEqual(visitor_resp.status_code, 200)
        self.assertContains(visitor_resp, 'Rohan Deshmukh')

    def test_admin_crud_host_and_delete_visit(self):
        self.client.force_login(self.admin)
        create_host = self.client.post(
            reverse('visitors:host_create'),
            {
                'full_name': 'Priya Nair',
                'department': 'Operations',
                'designation': 'Manager',
                'email': 'priya.nair@example.edu',
                'phone': '+91 99001 12233',
                'office_location': 'North Wing 101',
                'is_active': True,
            },
        )
        self.assertRedirects(create_host, reverse('visitors:host_list'))
        self.assertTrue(Host.objects.filter(email='priya.nair@example.edu').exists())

        del_visit = self.client.post(reverse('visitors:visit_delete', args=[self.visit.pk]))
        self.assertRedirects(del_visit, reverse('visitors:visit_list'))
        self.assertFalse(Visit.objects.filter(pk=self.visit.pk).exists())
