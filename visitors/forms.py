"""
Data entry and validation forms for Hosts, Visitors, and Visits.
"""

import re
from django import forms
from django.db.models import Q
from django.utils import timezone

from .models import Host, Visit, Visitor


def _validate_phone(phone, required=True):
    """Ensure phone numbers contain 7 to 15 digits."""
    cleaned = (phone or '').strip()
    if not cleaned:
        if required:
            raise forms.ValidationError('Phone number is required.')
        return ''
    digits = re.sub(r'\D', '', cleaned)
    if not (7 <= len(digits) <= 15):
        raise forms.ValidationError('Enter a valid phone number with 7 to 15 digits.')
    return cleaned


class HostForm(forms.ModelForm):
    """Form to create or update Host directory records (Admin only)."""

    class Meta:
        model = Host
        fields = ['full_name', 'department', 'designation', 'email', 'phone', 'office_location', 'is_active']
        labels = {
            'full_name': 'Host Full Name',
            'department': 'Department',
            'designation': 'Designation / Title',
            'email': 'Official Email',
            'phone': 'Contact Phone',
            'office_location': 'Office / Cabin Location',
            'is_active': 'Available to Receive Visitors',
        }
        help_texts = {
            'office_location': 'Building, floor, or room number (e.g. Block A - Room 204).',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dr. Meera Krishnan'}),
            'department': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Computer Science'}),
            'designation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Associate Professor'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'meera.k@organization.edu'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98450 11223'}),
            'office_location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Central Block, Room 302'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_full_name(self):
        name = self.cleaned_data['full_name'].strip()
        if len(name) < 2:
            raise forms.ValidationError('Host name must be at least 2 characters long.')
        return name

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = Host.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A host with this email address already exists.')
        return email

    def clean_phone(self):
        return _validate_phone(self.cleaned_data.get('phone', ''), required=True)


class VisitorForm(forms.ModelForm):
    """Form to register or update a Visitor profile."""

    class Meta:
        model = Visitor
        fields = ['full_name', 'phone', 'email', 'company', 'id_proof_type', 'id_proof_number']
        labels = {
            'full_name': 'Visitor Full Name',
            'phone': 'Mobile / Phone Number',
            'email': 'Email Address (Optional)',
            'company': 'Organization / Company',
            'id_proof_type': 'ID Proof Type',
            'id_proof_number': 'ID Proof Number',
        }
        help_texts = {
            'id_proof_number': 'Enter the reference number printed on the verified photo ID.',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Rohan Deshmukh'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98111 22334'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'rohan@company.com'}),
            'company': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Acme Technologies'}),
            'id_proof_type': forms.Select(attrs={'class': 'form-control'}),
            'id_proof_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ID-9045-2211'}),
        }

    def clean_full_name(self):
        name = self.cleaned_data['full_name'].strip()
        if len(name) < 2:
            raise forms.ValidationError('Visitor name must be at least 2 characters long.')
        return name

    def clean_phone(self):
        return _validate_phone(self.cleaned_data.get('phone', ''), required=True)

    def clean_id_proof_number(self):
        id_num = self.cleaned_data['id_proof_number'].strip().upper()
        if len(id_num) < 4:
            raise forms.ValidationError('ID proof number must be at least 4 characters.')
        return id_num


class VisitForm(forms.ModelForm):
    """Form to schedule, log, or update a Visit pass."""

    class Meta:
        model = Visit
        fields = [
            'visitor',
            'host',
            'purpose',
            'visit_date',
            'expected_time',
            'badge_number',
            'status',
            'check_in_time',
            'check_out_time',
            'notes',
        ]
        labels = {
            'visitor': 'Visitor',
            'host': 'Host to Meet',
            'purpose': 'Purpose of Visit',
            'visit_date': 'Visit Date',
            'expected_time': 'Expected Arrival Time',
            'badge_number': 'Visitor Badge Number',
            'status': 'Visit Status',
            'check_in_time': 'Check-In Timestamp',
            'check_out_time': 'Check-Out Timestamp',
            'notes': 'Security / Gate Notes',
        }
        help_texts = {
            'badge_number': 'Unique pass identifier (e.g. VMS-1009).',
            'check_in_time': 'Filled automatically when marked Checked In if left blank.',
        }
        widgets = {
            'visitor': forms.Select(attrs={'class': 'form-control'}),
            'host': forms.Select(attrs={'class': 'form-control'}),
            'purpose': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Project review meeting'}),
            'visit_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'expected_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'badge_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'VMS-1001'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'check_in_time': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
            'check_out_time': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Laptop carried, gate pass issued...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['check_in_time'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
        self.fields['check_out_time'].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']
        if self.instance.pk and self.instance.host_id:
            self.fields['host'].queryset = Host.objects.filter(
                Q(is_active=True) | Q(pk=self.instance.host_id)
            ).order_by('full_name')
        else:
            self.fields['host'].queryset = Host.objects.filter(is_active=True).order_by('full_name')
        self.fields['visitor'].queryset = Visitor.objects.order_by('full_name')

    def clean_purpose(self):
        purpose = self.cleaned_data['purpose'].strip()
        if len(purpose) < 3:
            raise forms.ValidationError('Please enter a meaningful purpose of at least 3 characters.')
        return purpose

    def clean_badge_number(self):
        badge = self.cleaned_data['badge_number'].strip().upper()
        if len(badge) < 3:
            raise forms.ValidationError('Badge number must be at least 3 characters.')
        qs = Visit.objects.filter(badge_number__iexact=badge)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('This badge number is already assigned to another visit.')
        return badge

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get('status')
        check_in = cleaned.get('check_in_time')
        check_out = cleaned.get('check_out_time')

        if status == Visit.STATUS_CHECKED_IN and not check_in:
            check_in = timezone.now()
            cleaned['check_in_time'] = check_in

        if check_out and not check_in:
            self.add_error('check_in_time', 'Check-in time is required when a check-out time is provided.')

        if check_in and check_out and check_out <= check_in:
            self.add_error('check_out_time', 'Check-out time must be later than the check-in time.')

        if status == Visit.STATUS_CHECKED_OUT:
            if not check_in:
                self.add_error('check_in_time', 'Check-in time is required for a Checked Out visit.')
            if not check_out:
                cleaned['check_out_time'] = timezone.now()
                if check_in and cleaned['check_out_time'] <= check_in:
                    self.add_error('check_out_time', 'Enter a check-out time later than the check-in time.')

        return cleaned
