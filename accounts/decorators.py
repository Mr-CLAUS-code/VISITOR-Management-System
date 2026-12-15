"""
Role-based access control helpers and decorators.
"""

from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import UserProfile


def is_admin(user):
    """Return True if the authenticated user has the Admin role."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.role == UserProfile.ROLE_ADMIN)


def admin_required(view_func):
    """Allow access only to authenticated users with the Admin role."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied('Administrator privileges are required to access this resource.')
        return view_func(request, *args, **kwargs)

    return _wrapped
