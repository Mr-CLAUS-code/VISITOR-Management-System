from django.contrib import admin

from .models import Host, Visit, Visitor


@admin.register(Host)
class HostAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'department', 'email', 'office_location', 'is_active')
    list_filter = ('department', 'is_active')
    search_fields = ('full_name', 'department', 'email')


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'company', 'id_proof_type', 'created_at')
    list_filter = ('id_proof_type',)
    search_fields = ('full_name', 'phone', 'company', 'id_proof_number')


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('badge_number', 'visitor', 'host', 'visit_date', 'status', 'check_in_time', 'check_out_time')
    list_filter = ('status', 'visit_date', 'host__department')
    search_fields = ('badge_number', 'visitor__full_name', 'host__full_name', 'purpose')
