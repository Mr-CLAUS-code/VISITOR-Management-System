"""
Root URL configuration for Visitor Management System.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('visitors.urls')),
]

handler403 = 'accounts.views.permission_denied_view'
