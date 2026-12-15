"""
Views for the Visitor Management System dashboard, CRUD, search, and filtering.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, is_admin

from .forms import HostForm, VisitForm, VisitorForm
from .models import Host, Visit, Visitor


def _suggest_badge_number():
    """Generate the next sequential VMS badge identifier."""
    last_visit = Visit.objects.order_by('-id').first()
    next_num = (last_visit.id + 1001) if last_visit else 1001
    candidate = f'VMS-{next_num}'
    while Visit.objects.filter(badge_number__iexact=candidate).exists():
        next_num += 1
        candidate = f'VMS-{next_num}'
    return candidate


def _can_modify_visit(user, visit):
    """Admins can modify any visit; Users can modify visits they logged."""
    return is_admin(user) or visit.logged_by_id == user.id


def home_view(request):
    """Application-specific landing page with live summary stats and navigation."""
    today = timezone.localdate()
    stats = {
        'total_visitors': Visitor.objects.count(),
        'active_hosts': Host.objects.filter(is_active=True).count(),
        'checked_in_now': Visit.objects.filter(status=Visit.STATUS_CHECKED_IN).count(),
        'scheduled_today': Visit.objects.filter(visit_date=today, status=Visit.STATUS_SCHEDULED).count(),
        'total_visits': Visit.objects.count(),
    }
    return render(request, 'visitors/home.html', {'stats': stats})


@login_required
def dashboard_view(request):
    """Authenticated operational dashboard for front-desk and administrators."""
    today = timezone.localdate()
    active_visits = (
        Visit.objects.select_related('visitor', 'host', 'logged_by')
        .filter(status=Visit.STATUS_CHECKED_IN)
        .order_by('-check_in_time', '-created_at')
    )
    scheduled_today = (
        Visit.objects.select_related('visitor', 'host', 'logged_by')
        .filter(visit_date=today, status=Visit.STATUS_SCHEDULED)
        .order_by('expected_time', 'created_at')
    )
    recent_visits = (
        Visit.objects.select_related('visitor', 'host', 'logged_by')
        .order_by('-created_at')[:6]
    )

    stats = {
        'checked_in_now': active_visits.count(),
        'scheduled_today': scheduled_today.count(),
        'checked_out_today': Visit.objects.filter(visit_date=today, status=Visit.STATUS_CHECKED_OUT).count(),
        'total_visitors': Visitor.objects.count(),
        'active_hosts': Host.objects.filter(is_active=True).count(),
    }
    return render(request, 'visitors/dashboard.html', {
        'stats': stats,
        'active_visits': active_visits[:8],
        'scheduled_today': scheduled_today[:8],
        'recent_visits': recent_visits,
        'today': today,
    })


@login_required
def visit_list_view(request):
    """List, search, and filter all visit logs."""
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    host_filter = request.GET.get('host', '').strip()
    department_filter = request.GET.get('department', '').strip()
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()

    visits = Visit.objects.select_related('visitor', 'host', 'logged_by').all()

    if query:
        visits = visits.filter(
            Q(badge_number__icontains=query)
            | Q(purpose__icontains=query)
            | Q(visitor__full_name__icontains=query)
            | Q(visitor__phone__icontains=query)
            | Q(visitor__company__icontains=query)
            | Q(host__full_name__icontains=query)
            | Q(host__department__icontains=query)
        )
    if status_filter in dict(Visit.STATUS_CHOICES):
        visits = visits.filter(status=status_filter)
    if host_filter.isdigit():
        visits = visits.filter(host_id=int(host_filter))
    if department_filter:
        visits = visits.filter(host__department__iexact=department_filter)
    if date_from:
        visits = visits.filter(visit_date__gte=date_from)
    if date_to:
        visits = visits.filter(visit_date__lte=date_to)

    paginator = Paginator(visits, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    hosts = Host.objects.order_by('full_name')
    departments = Host.objects.values_list('department', flat=True).distinct().order_by('department')

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'visitors/visit_list.html', {
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'host_filter': host_filter,
        'department_filter': department_filter,
        'date_from': date_from,
        'date_to': date_to,
        'status_choices': Visit.STATUS_CHOICES,
        'hosts': hosts,
        'departments': departments,
        'filter_querystring': query_params.urlencode(),
    })


@login_required
def visit_detail_view(request, pk):
    """Display full visit pass details and permitted actions."""
    visit = get_object_or_404(
        Visit.objects.select_related('visitor', 'host', 'logged_by'),
        pk=pk,
    )
    return render(request, 'visitors/visit_detail.html', {
        'visit': visit,
        'can_edit': _can_modify_visit(request.user, visit),
    })


@login_required
def visit_create_view(request):
    """Schedule or log a new visit."""
    initial = {'badge_number': _suggest_badge_number(), 'visit_date': timezone.localdate()}
    visitor_id = request.GET.get('visitor')
    if visitor_id and visitor_id.isdigit() and Visitor.objects.filter(pk=int(visitor_id)).exists():
        initial['visitor'] = int(visitor_id)

    if request.method == 'POST':
        form = VisitForm(request.POST)
        if form.is_valid():
            visit = form.save(commit=False)
            visit.logged_by = request.user
            visit.save()
            messages.success(request, f'Visit pass {visit.badge_number} created successfully.')
            return redirect('visitors:visit_detail', pk=visit.pk)
    else:
        form = VisitForm(initial=initial)

    return render(request, 'visitors/visit_form.html', {
        'form': form,
        'title': 'Log / Schedule New Visit',
        'submit_label': 'Save Visit Pass',
    })


@login_required
def visit_update_view(request, pk):
    """Update a visit pass (Admin or original creator only)."""
    visit = get_object_or_404(Visit, pk=pk)
    if not _can_modify_visit(request.user, visit):
        raise PermissionDenied('You can only edit visits you logged, unless you are an Admin.')

    if request.method == 'POST':
        form = VisitForm(request.POST, instance=visit)
        if form.is_valid():
            form.save()
            messages.success(request, f'Visit pass {visit.badge_number} updated.')
            return redirect('visitors:visit_detail', pk=visit.pk)
    else:
        form = VisitForm(instance=visit)

    return render(request, 'visitors/visit_form.html', {
        'form': form,
        'visit': visit,
        'title': f'Edit Visit Pass {visit.badge_number}',
        'submit_label': 'Update Visit Pass',
    })


@admin_required
def visit_delete_view(request, pk):
    """Delete a visit pass (Admin only)."""
    visit = get_object_or_404(Visit.objects.select_related('visitor', 'host'), pk=pk)
    if request.method == 'POST':
        badge = visit.badge_number
        visit.delete()
        messages.success(request, f'Visit pass {badge} deleted.')
        return redirect('visitors:visit_list')
    return render(request, 'visitors/confirm_delete.html', {
        'object_name': f'Visit Pass {visit.badge_number} ({visit.visitor.full_name})',
        'cancel_url': redirect('visitors:visit_detail', pk=visit.pk).url,
        'warning': 'This will permanently delete this visit entry from the log.',
    })


@login_required
@require_POST
def visit_check_in_view(request, pk):
    """Quick action to mark a scheduled visit as Checked In."""
    visit = get_object_or_404(Visit, pk=pk)
    if not _can_modify_visit(request.user, visit):
        raise PermissionDenied('Only Admins or the user who logged this visit can check in the visitor.')

    if visit.status != Visit.STATUS_SCHEDULED:
        messages.warning(request, f'Visit {visit.badge_number} is already {visit.get_status_display()}.')
    else:
        visit.status = Visit.STATUS_CHECKED_IN
        visit.check_in_time = timezone.now()
        visit.save(update_fields=['status', 'check_in_time', 'updated_at'])
        messages.success(request, f'{visit.visitor.full_name} checked in (Badge {visit.badge_number}).')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('visitors:visit_detail', pk=visit.pk)


@login_required
@require_POST
def visit_check_out_view(request, pk):
    """Quick action to mark a checked-in visit as Checked Out."""
    visit = get_object_or_404(Visit, pk=pk)
    if not _can_modify_visit(request.user, visit):
        raise PermissionDenied('Only Admins or the user who logged this visit can check out the visitor.')

    if visit.status != Visit.STATUS_CHECKED_IN:
        messages.warning(request, f'Visit {visit.badge_number} is not currently checked in.')
    else:
        now = timezone.now()
        if not visit.check_in_time:
            visit.check_in_time = now
        visit.status = Visit.STATUS_CHECKED_OUT
        visit.check_out_time = now
        visit.save(update_fields=['status', 'check_in_time', 'check_out_time', 'updated_at'])
        messages.success(request, f'{visit.visitor.full_name} checked out (Badge {visit.badge_number}).')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('visitors:visit_detail', pk=visit.pk)


@login_required
def visitor_list_view(request):
    """List, search, and filter registered visitors."""
    query = request.GET.get('q', '').strip()
    id_type = request.GET.get('id_proof_type', '').strip()

    visitors = Visitor.objects.annotate(visit_count=Count('visits')).order_by('full_name')
    if query:
        visitors = visitors.filter(
            Q(full_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query)
            | Q(company__icontains=query)
            | Q(id_proof_number__icontains=query)
        )
    if id_type in dict(Visitor.ID_PROOF_CHOICES):
        visitors = visitors.filter(id_proof_type=id_type)

    paginator = Paginator(visitors, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'visitors/visitor_list.html', {
        'page_obj': page_obj,
        'query': query,
        'id_type': id_type,
        'id_proof_choices': Visitor.ID_PROOF_CHOICES,
        'filter_querystring': query_params.urlencode(),
    })


@login_required
def visitor_detail_view(request, pk):
    """Show visitor profile and their complete visit history."""
    visitor = get_object_or_404(Visitor.objects.select_related('created_by'), pk=pk)
    visits = visitor.visits.select_related('host', 'logged_by').order_by('-visit_date', '-created_at')
    return render(request, 'visitors/visitor_detail.html', {
        'visitor': visitor,
        'visits': visits,
    })


@login_required
def visitor_create_view(request):
    """Register a new visitor profile."""
    if request.method == 'POST':
        form = VisitorForm(request.POST)
        if form.is_valid():
            visitor = form.save(commit=False)
            visitor.created_by = request.user
            visitor.save()
            messages.success(request, f'Visitor "{visitor.full_name}" registered successfully.')
            return redirect('visitors:visitor_detail', pk=visitor.pk)
    else:
        form = VisitorForm()

    return render(request, 'visitors/visitor_form.html', {
        'form': form,
        'title': 'Register New Visitor',
        'submit_label': 'Register Visitor',
    })


@admin_required
def visitor_update_view(request, pk):
    """Modify an existing visitor profile (Admin only)."""
    visitor = get_object_or_404(Visitor, pk=pk)
    if request.method == 'POST':
        form = VisitorForm(request.POST, instance=visitor)
        if form.is_valid():
            form.save()
            messages.success(request, f'Visitor "{visitor.full_name}" updated.')
            return redirect('visitors:visitor_detail', pk=visitor.pk)
    else:
        form = VisitorForm(instance=visitor)

    return render(request, 'visitors/visitor_form.html', {
        'form': form,
        'visitor': visitor,
        'title': f'Edit Visitor: {visitor.full_name}',
        'submit_label': 'Update Visitor',
    })


@admin_required
def visitor_delete_view(request, pk):
    """Delete a visitor profile and associated visits (Admin only)."""
    visitor = get_object_or_404(Visitor, pk=pk)
    if request.method == 'POST':
        name = visitor.full_name
        visitor.delete()
        messages.success(request, f'Visitor "{name}" and their visit logs were deleted.')
        return redirect('visitors:visitor_list')
    return render(request, 'visitors/confirm_delete.html', {
        'object_name': f'Visitor {visitor.full_name}',
        'cancel_url': redirect('visitors:visitor_detail', pk=visitor.pk).url,
        'warning': 'Deleting this visitor will also remove all visit passes linked to them.',
    })


@login_required
def host_list_view(request):
    """Browse, search, and filter internal hosts."""
    query = request.GET.get('q', '').strip()
    department_filter = request.GET.get('department', '').strip()
    active_filter = request.GET.get('active', '').strip()

    hosts = Host.objects.annotate(visit_count=Count('visits')).order_by('full_name')
    if query:
        hosts = hosts.filter(
            Q(full_name__icontains=query)
            | Q(department__icontains=query)
            | Q(designation__icontains=query)
            | Q(office_location__icontains=query)
            | Q(email__icontains=query)
        )
    if department_filter:
        hosts = hosts.filter(department__iexact=department_filter)
    if active_filter == 'yes':
        hosts = hosts.filter(is_active=True)
    elif active_filter == 'no':
        hosts = hosts.filter(is_active=False)

    paginator = Paginator(hosts, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    departments = Host.objects.values_list('department', flat=True).distinct().order_by('department')

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'visitors/host_list.html', {
        'page_obj': page_obj,
        'query': query,
        'department_filter': department_filter,
        'active_filter': active_filter,
        'departments': departments,
        'filter_querystring': query_params.urlencode(),
    })


@admin_required
def host_create_view(request):
    """Add a new host to the directory (Admin only)."""
    if request.method == 'POST':
        form = HostForm(request.POST)
        if form.is_valid():
            host = form.save()
            messages.success(request, f'Host "{host.full_name}" added successfully.')
            return redirect('visitors:host_list')
    else:
        form = HostForm()

    return render(request, 'visitors/host_form.html', {
        'form': form,
        'title': 'Add New Host',
        'submit_label': 'Save Host',
    })


@admin_required
def host_update_view(request, pk):
    """Edit a host record (Admin only)."""
    host = get_object_or_404(Host, pk=pk)
    if request.method == 'POST':
        form = HostForm(request.POST, instance=host)
        if form.is_valid():
            form.save()
            messages.success(request, f'Host "{host.full_name}" updated.')
            return redirect('visitors:host_list')
    else:
        form = HostForm(instance=host)

    return render(request, 'visitors/host_form.html', {
        'form': form,
        'host': host,
        'title': f'Edit Host: {host.full_name}',
        'submit_label': 'Update Host',
    })


@admin_required
def host_delete_view(request, pk):
    """Delete a host if no visits reference them (Admin only)."""
    host = get_object_or_404(Host, pk=pk)
    if request.method == 'POST':
        try:
            name = host.full_name
            host.delete()
            messages.success(request, f'Host "{name}" deleted.')
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{host.full_name}" because existing visit records reference this host. '
                'Mark them as inactive instead.',
            )
        return redirect('visitors:host_list')

    return render(request, 'visitors/confirm_delete.html', {
        'object_name': f'Host {host.full_name} ({host.department})',
        'cancel_url': redirect('visitors:host_list').url,
        'warning': 'Hosts with logged visits are protected from deletion; mark inactive if needed.',
    })
