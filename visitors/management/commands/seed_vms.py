"""
Management command to populate realistic sample Hosts, Visitors, and Visits.
"""

from datetime import time, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from visitors.models import Host, Visit, Visitor


class Command(BaseCommand):
    help = 'Seed the SQLite database with sample hosts, visitors, and visit logs.'

    def handle(self, *args, **options):
        hosts_data = [
            {
                'full_name': 'Dr. Meera Krishnan',
                'department': 'Computer Science',
                'designation': 'Associate Professor',
                'email': 'meera.krishnan@campus.edu',
                'phone': '+91 98450 11223',
                'office_location': 'Central Block, Room 302',
                'is_active': True,
            },
            {
                'full_name': 'Arjun Menon',
                'department': 'Human Resources',
                'designation': 'HR Manager',
                'email': 'arjun.menon@campus.edu',
                'phone': '+91 98451 22334',
                'office_location': 'Admin Wing, Room 105',
                'is_active': True,
            },
            {
                'full_name': 'Priya Sharma',
                'department': 'Operations & Facilities',
                'designation': 'Facilities Lead',
                'email': 'priya.sharma@campus.edu',
                'phone': '+91 98452 33445',
                'office_location': 'North Block, Ground Floor',
                'is_active': True,
            },
            {
                'full_name': 'KarthikSubramanian',
                'department': 'Finance & Accounts',
                'designation': 'Senior Accounts Officer',
                'email': 'karthik.s@campus.edu',
                'phone': '+91 98453 44556',
                'office_location': 'Admin Wing, Room 210',
                'is_active': True,
            },
            {
                'full_name': 'Neha Kulkarni',
                'department': 'Research & Innovation',
                'designation': 'Program Coordinator',
                'email': 'neha.k@campus.edu',
                'phone': '+91 98454 55667',
                'office_location': 'Innovation Hub, Lab 4',
                'is_active': False,
            },
        ]

        hosts = {}
        for item in hosts_data:
            if item['full_name'] == 'KarthikSubramanian':
                item['full_name'] = 'Karthik Subramanian'
            host, _ = Host.objects.get_or_create(email=item['email'], defaults=item)
            hosts[item['email']] = host

        visitors_data = [
            {
                'full_name': 'Rohan Deshmukh',
                'phone': '+91 98111 22334',
                'email': 'rohan.d@acmetech.in',
                'company': 'Acme Technologies',
                'id_proof_type': Visitor.ID_GOVERNMENT,
                'id_proof_number': 'IND-8834-1120',
            },
            {
                'full_name': 'Ananya Iyer',
                'phone': '+91 98222 33445',
                'email': 'ananya.iyer@cloudbridge.io',
                'company': 'CloudBridge Solutions',
                'id_proof_type': Visitor.ID_INSTITUTIONAL,
                'id_proof_number': 'CB-EMP-4421',
            },
            {
                'full_name': 'Vikramaditya Rao',
                'phone': '+91 98333 44556',
                'email': 'vikram.rao@auditors.co',
                'company': 'Rao & Associates LLP',
                'id_proof_type': Visitor.ID_PASSPORT,
                'id_proof_number': 'Z4920183',
            },
            {
                'full_name': 'Sneha Patel',
                'phone': '+91 98444 55667',
                'email': 'sneha.patel@vendorworks.com',
                'company': 'VendorWorks Logistics',
                'id_proof_type': Visitor.ID_DRIVING,
                'id_proof_number': 'KA01-2021-8891',
            },
            {
                'full_name': 'David Mathew',
                'phone': '+91 98555 66778',
                'email': 'david.m@edutech.org',
                'company': 'EduTech Foundation',
                'id_proof_type': Visitor.ID_GOVERNMENT,
                'id_proof_number': 'IND-7712-9034',
            },
        ]

        visitors = {}
        for item in visitors_data:
            visitor, _ = Visitor.objects.get_or_create(
                id_proof_number=item['id_proof_number'],
                defaults=item,
            )
            visitors[item['id_proof_number']] = visitor

        now = timezone.now()
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)

        visits_data = [
            {
                'badge_number': 'VMS-1001',
                'visitor': visitors['IND-8834-1120'],
                'host': hosts['meera.krishnan@campus.edu'],
                'purpose': 'Industry collaboration and capstone review',
                'visit_date': today,
                'expected_time': time(10, 0),
                'check_in_time': now - timedelta(hours=1, minutes=20),
                'check_out_time': None,
                'status': Visit.STATUS_CHECKED_IN,
                'notes': 'Carrying company laptop; badge verified at Gate 1.',
            },
            {
                'badge_number': 'VMS-1002',
                'visitor': visitors['CB-EMP-4421'],
                'host': hosts['arjun.menon@campus.edu'],
                'purpose': 'Campus recruitment coordination meeting',
                'visit_date': today,
                'expected_time': time(14, 30),
                'check_in_time': None,
                'check_out_time': None,
                'status': Visit.STATUS_SCHEDULED,
                'notes': 'Pre-approved by HR office.',
            },
            {
                'badge_number': 'VMS-1003',
                'visitor': visitors['Z4920183'],
                'host': hosts['karthik.s@campus.edu'],
                'purpose': 'Annual financial compliance audit',
                'visit_date': today,
                'expected_time': time(9, 30),
                'check_in_time': now - timedelta(hours=3),
                'check_out_time': now - timedelta(hours=1),
                'status': Visit.STATUS_CHECKED_OUT,
                'notes': 'Audit documentation handed over.',
            },
            {
                'badge_number': 'VMS-1004',
                'visitor': visitors['KA01-2021-8891'],
                'host': hosts['priya.sharma@campus.edu'],
                'purpose': 'Network equipment delivery & installation',
                'visit_date': today,
                'expected_time': time(11, 15),
                'check_in_time': now - timedelta(minutes=45),
                'check_out_time': None,
                'status': Visit.STATUS_CHECKED_IN,
                'notes': 'Escorted to server room.',
            },
            {
                'badge_number': 'VMS-1005',
                'visitor': visitors['IND-7712-9034'],
                'host': hosts['meera.krishnan@campus.edu'],
                'purpose': 'Guest lecture planning discussion',
                'visit_date': yesterday,
                'expected_time': time(15, 0),
                'check_in_time': now - timedelta(days=1, hours=2),
                'check_out_time': now - timedelta(days=1, hours=1),
                'status': Visit.STATUS_CHECKED_OUT,
                'notes': 'Completed on schedule.',
            },
            {
                'badge_number': 'VMS-1006',
                'visitor': visitors['IND-8834-1120'],
                'host': hosts['neha.k@campus.edu'],
                'purpose': 'Lab demonstration slot',
                'visit_date': yesterday,
                'expected_time': time(16, 0),
                'check_in_time': None,
                'check_out_time': None,
                'status': Visit.STATUS_CANCELLED,
                'notes': 'Rescheduled by visitor.',
            },
        ]

        created_count = 0
        for item in visits_data:
            _, created = Visit.objects.get_or_create(
                badge_number=item['badge_number'],
                defaults=item,
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {Host.objects.count()} hosts, '
                f'{Visitor.objects.count()} visitors, '
                f'{Visit.objects.count()} visits ({created_count} newly added).'
            )
        )
