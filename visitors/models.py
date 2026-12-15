"""
Database models for the Visitor Management System.
"""

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Host(models.Model):
    """Represents an internal employee or faculty member hosting visitors."""

    full_name = models.CharField(max_length=120)
    department = models.CharField(max_length=100)
    designation = models.CharField(max_length=100, blank=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    office_location = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        return f'{self.full_name} ({self.department})'


class Visitor(models.Model):
    """Represents a visitor profile that can have multiple logged visits."""

    ID_GOVERNMENT = 'govt_id'
    ID_PASSPORT = 'passport'
    ID_DRIVING = 'driving_license'
    ID_INSTITUTIONAL = 'institutional_id'
    ID_OTHER = 'other'
    ID_PROOF_CHOICES = [
        (ID_GOVERNMENT, 'Government National ID'),
        (ID_PASSPORT, 'Passport'),
        (ID_DRIVING, 'Driving License'),
        (ID_INSTITUTIONAL, 'Employee / Student ID'),
        (ID_OTHER, 'Other Photo ID'),
    ]

    full_name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20)
    company = models.CharField(max_length=120, blank=True)
    id_proof_type = models.CharField(max_length=30, choices=ID_PROOF_CHOICES, default=ID_GOVERNMENT)
    id_proof_number = models.CharField(max_length=50)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registered_visitors',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        org = f' - {self.company}' if self.company else ''
        return f'{self.full_name}{org}'


class Visit(models.Model):
    """Represents a scheduled or active visit linking a Visitor and a Host."""

    STATUS_SCHEDULED = 'scheduled'
    STATUS_CHECKED_IN = 'checked_in'
    STATUS_CHECKED_OUT = 'checked_out'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_SCHEDULED, 'Scheduled'),
        (STATUS_CHECKED_IN, 'Checked In'),
        (STATUS_CHECKED_OUT, 'Checked Out'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    visitor = models.ForeignKey(Visitor, on_delete=models.CASCADE, related_name='visits')
    host = models.ForeignKey(Host, on_delete=models.PROTECT, related_name='visits')
    purpose = models.CharField(max_length=200)
    visit_date = models.DateField(default=timezone.localdate)
    expected_time = models.TimeField(null=True, blank=True)
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)
    badge_number = models.CharField(max_length=30, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SCHEDULED)
    notes = models.TextField(blank=True)
    logged_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logged_visits',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-visit_date', '-created_at']

    def __str__(self):
        return f'{self.badge_number}: {self.visitor.full_name} -> {self.host.full_name}'

    @property
    def duration_display(self):
        """Return formatted duration between check-in and check-out."""
        if not self.check_in_time or not self.check_out_time:
            return '-'
        delta = self.check_out_time - self.check_in_time
        total_minutes = max(0, int(delta.total_seconds() // 60))
        hours, minutes = divmod(total_minutes, 60)
        if hours:
            return f'{hours}h {minutes}m'
        return f'{minutes}m'
