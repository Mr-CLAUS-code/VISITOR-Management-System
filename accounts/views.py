"""
Views for user authentication, registration, profile, and role management.
"""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import admin_required, is_admin
from .forms import StyledAuthenticationForm, UserRegistrationForm, UserRoleUpdateForm
from .models import UserProfile


class CustomLoginView(LoginView):
    """Render and process login using styled authentication form."""

    template_name = 'accounts/login.html'
    authentication_form = StyledAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f'Welcome back, {form.get_user().get_full_name() or form.get_user().username}!')
        return super().form_valid(form)


class CustomLogoutView(LogoutView):
    """Log out user via POST and show confirmation banner."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.method == 'POST':
            messages.info(request, 'You have been signed out safely.')
        return super().dispatch(request, *args, **kwargs)


def register_view(request):
    """Register a new standard User account."""
    if request.user.is_authenticated:
        return redirect('visitors:dashboard')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully! You are signed in as a standard User.')
            return redirect('visitors:dashboard')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile_view(request):
    """Display the authenticated user's profile, role permissions, and logged visits count."""
    recent_visits = request.user.logged_visits.select_related('visitor', 'host').order_by('-created_at')[:5]
    return render(request, 'accounts/profile.html', {
        'profile': request.user.profile,
        'is_admin_user': is_admin(request.user),
        'recent_visits': recent_visits,
    })


@admin_required
def user_list_view(request):
    """Admin-only view listing all accounts with search and role filter."""
    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()

    users = User.objects.select_related('profile').order_by('username')
    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(profile__department__icontains=query)
        )
    if role_filter in (UserProfile.ROLE_ADMIN, UserProfile.ROLE_USER):
        users = users.filter(profile__role=role_filter)

    return render(request, 'accounts/user_list.html', {
        'users': users,
        'query': query,
        'role_filter': role_filter,
        'role_choices': UserProfile.ROLE_CHOICES,
    })


@admin_required
def user_role_edit_view(request, pk):
    """Admin-only view to modify another user's role, department, and active status."""
    target_user = get_object_or_404(User.objects.select_related('profile'), pk=pk)
    profile = target_user.profile

    if request.method == 'POST':
        form = UserRoleUpdateForm(request.POST)
        if form.is_valid():
            new_role = form.cleaned_data['role']
            new_active = form.cleaned_data['is_active']

            if target_user == request.user and (new_role != UserProfile.ROLE_ADMIN or not new_active):
                messages.error(request, 'You cannot remove your own Admin role or deactivate your own account.')
            else:
                profile.role = new_role
                profile.department = form.cleaned_data['department'].strip()
                profile.phone = form.cleaned_data['phone'].strip()
                profile.save()

                target_user.is_active = new_active
                target_user.save(update_fields=['is_active'])
                messages.success(request, f'Updated permissions for {target_user.username}.')
                return redirect('accounts:user_list')
    else:
        form = UserRoleUpdateForm(initial={
            'role': profile.role,
            'department': profile.department,
            'phone': profile.phone,
            'is_active': target_user.is_active,
        })

    return render(request, 'accounts/user_role_edit.html', {
        'target_user': target_user,
        'form': form,
    })


def permission_denied_view(request, exception=None):
    """Custom 403 Access Denied handler for unauthorized role/URL access."""
    return render(
        request,
        '403.html',
        {'reason': str(exception) if exception else 'You do not have permission to access this page.'},
        status=403,
    )
