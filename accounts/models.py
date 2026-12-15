"""
Models for user roles and profiles in the Visitor Management System.
"""

from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Stores the application role and contact metadata for each user."""

    ROLE_ADMIN = 'admin'
    ROLE_USER = 'user'
    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_USER, 'User'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_USER)
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['user__username']

    def __str__(self):
        return f'{self.user.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        """Return True if this profile carries Administrator privileges."""
        return self.role == self.ROLE_ADMIN or self.user.is_superuser


@receiver(post_save, sender=User)
def create_or_sync_user_profile(sender, instance, created, **kwargs):
    """Ensure every User always has an associated UserProfile."""
    if created:
        default_role = UserProfile.ROLE_ADMIN if instance.is_superuser else UserProfile.ROLE_USER
        UserProfile.objects.create(user=instance, role=default_role)
    else:
        profile, profile_created = UserProfile.objects.get_or_create(
            user=instance,
            defaults={
                'role': UserProfile.ROLE_ADMIN if instance.is_superuser else UserProfile.ROLE_USER
            },
        )
        if not profile_created and instance.is_superuser and profile.role != UserProfile.ROLE_ADMIN:
            profile.role = UserProfile.ROLE_ADMIN
            profile.save(update_fields=['role'])
