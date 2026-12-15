"""
Template context processor exposing current user's RBAC role flags.
"""

from .decorators import is_admin


def role_context(request):
    """Provide `is_admin_user` and `user_role_label` across all templates."""
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        admin_flag = is_admin(user)
        return {
            'is_admin_user': admin_flag,
            'user_role_label': 'Admin' if admin_flag else 'User',
        }
    return {
        'is_admin_user': False,
        'user_role_label': 'Guest',
    }
