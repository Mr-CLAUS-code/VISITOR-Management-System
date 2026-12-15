"""
Authentication, registration, and role management forms.
"""

import re
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile


def _validate_phone_digits(phone):
    """Validate optional/required phone values have 7 to 15 digits."""
    digits = re.sub(r'\D', '', phone or '')
    if phone and not (7 <= len(digits) <= 15):
        raise forms.ValidationError('Enter a valid phone number containing 7 to 15 digits.')
    return phone.strip()


class StyledAuthenticationForm(AuthenticationForm):
    """Login form with consistent CSS classes and accessible placeholders."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Enter your username',
            'autofocus': True,
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Enter your password',
        })


class UserRegistrationForm(UserCreationForm):
    """Public registration form that creates a standard User account."""

    first_name = forms.CharField(
        max_length=50,
        required=True,
        label='First Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Aarav'}),
    )
    last_name = forms.CharField(
        max_length=50,
        required=True,
        label='Last Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Nair'}),
    )
    email = forms.EmailField(
        required=True,
        label='Email Address',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com'}),
    )
    department = forms.CharField(
        max_length=100,
        required=False,
        label='Department / Desk',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Front Desk, Reception'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        label='Phone Number',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}),
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'department', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Choose a unique username',
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Create a strong password',
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm your password',
        })

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def clean_phone(self):
        return _validate_phone_digits(self.cleaned_data.get('phone', ''))

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile = user.profile
            profile.role = UserProfile.ROLE_USER
            profile.department = self.cleaned_data.get('department', '').strip()
            profile.phone = self.cleaned_data.get('phone', '').strip()
            profile.save()
        return user


class UserRoleUpdateForm(forms.Form):
    """Admin-only form to update a user's RBAC role, department, and active flag."""

    role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        label='Assigned Role',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    department = forms.CharField(
        max_length=100,
        required=False,
        label='Department / Desk',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        label='Phone Number',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    is_active = forms.BooleanField(
        required=False,
        label='Account Active',
        help_text='Inactive users cannot log in.',
    )

    def clean_phone(self):
        return _validate_phone_digits(self.cleaned_data.get('phone', ''))
