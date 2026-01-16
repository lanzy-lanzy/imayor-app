from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Report, ReportComment, IssueType
from .forms import ReportForm, ReportStatusForm, ReportCommentForm
from core.models import ActivityLog
from core.signals import create_report_notifications, create_comment_notifications


@login_required
def citizen_dashboard(request):
    """Citizen's personal dashboard with their reports"""
    reports = Report.objects.filter(reporter=request.user)
    
    # Stats
    stats = {
        'total': reports.count(),
        'pending': reports.filter(status=Report.Status.PENDING).count(),
        'in_progress': reports.filter(status=Report.Status.IN_PROGRESS).count(),
        'resolved': reports.filter(status=Report.Status.RESOLVED).count(),
    }
    
    # Recent reports
    recent_reports = reports[:5]
    
    return render(request, 'reports/citizen_dashboard.html', {
        'stats': stats,
        'recent_reports': recent_reports,
    })


@login_required
def submit_report(request):
    """Submit a new report"""
    if request.method == 'POST':
        form = ReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.barangay = request.user.barangay
            
            # Auto-assign department based on issue type
            if report.issue_type.department:
                report.assigned_department = report.issue_type.department
            
            report.save()
            
            # Create notifications for new report
            create_report_notifications(report, created=True)
            
            ActivityLog.objects.create(
                user=request.user,
                action='REPORT_SUBMITTED',
                description=f'Submitted report #{report.id}: {report.title}',
                ip_address=request.META.get('REMOTE_ADDR')
            )
            
            messages.success(request, f'Report #{report.id} submitted successfully!')
            
            if request.headers.get('HX-Request'):
                return HttpResponse(f'''
                    <div class="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded">
                        Report #{report.id} submitted successfully! 
                        <a href="/reports/{report.id}/" class="underline">View Report</a>
                    </div>
                ''')
            return redirect('reports:detail', pk=report.id)
    else:
        form = ReportForm()
    
    issue_types = IssueType.objects.all()
    return render(request, 'reports/submit_report.html', {
        'form': form,
        'issue_types': issue_types,
    })


@login_required
def report_detail(request, pk):
    """View report details"""
    report = get_object_or_404(Report, pk=pk)
    
    # Check access
    user = request.user
    can_view = (
        report.reporter == user or
        user.is_mayor or
        (user.is_department_staff and report.assigned_department == user.department)
    )
    
    if not can_view:
        messages.error(request, 'You do not have permission to view this report.')
        return redirect('core:home')
    
    # Get comments (filter internal for citizens)
    if user.is_citizen:
        comments = report.comments.filter(is_internal=False)
    else:
        comments = report.comments.all()
    
    # Forms for department staff
    status_form = ReportStatusForm(instance=report)
    comment_form = ReportCommentForm()
    
    return render(request, 'reports/report_detail.html', {
        'report': report,
        'comments': comments,
        'status_form': status_form,
        'comment_form': comment_form,
        'can_edit': user.is_department_staff or user.is_mayor,
    })


@login_required
def update_report_status(request, pk):
    """Update report status (HTMX)"""
    report = get_object_or_404(Report, pk=pk)
    
    if not (request.user.is_department_staff or request.user.is_mayor):
        return HttpResponse('Unauthorized', status=403)
    
    if request.method == 'POST':
        old_status = report.status
        form = ReportStatusForm(request.POST, instance=report)
        if form.is_valid():
            report = form.save(commit=False)
            
            # Set resolved timestamp
            if report.status == Report.Status.RESOLVED and old_status != Report.Status.RESOLVED:
                report.resolved_at = timezone.now()
            
            report.save()
            
            # Create notification if status changed
            if old_status != report.status:
                create_report_notifications(
                    report, 
                    created=False, 
                    status_changed=True, 
                    old_status=old_status
                )
            
            ActivityLog.objects.create(
                user=request.user,
                action='REPORT_UPDATED',
                description=f'Updated report #{report.id} status to {report.status}',
                ip_address=request.META.get('REMOTE_ADDR')
            )
            
            if request.headers.get('HX-Request'):
                return render(request, 'reports/partials/report_status_badge.html', {'report': report})
    
    return redirect('reports:detail', pk=pk)


@login_required
def add_comment(request, pk):
    """Add comment to report (HTMX)"""
    report = get_object_or_404(Report, pk=pk)
    
    if request.method == 'POST':
        form = ReportCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.report = report
            comment.author = request.user
            
            # Citizens can't post internal comments
            if request.user.is_citizen:
                comment.is_internal = False
            
            comment.save()
            
            # Create notifications for new comment
            create_comment_notifications(comment)
            
            if request.headers.get('HX-Request'):
                return render(request, 'reports/partials/comment.html', {'comment': comment})
    
    return redirect('reports:detail', pk=pk)


@login_required
def my_reports(request):
    """List all reports for current user"""
    reports = Report.objects.filter(reporter=request.user)
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        reports = reports.filter(status=status)
    
    paginator = Paginator(reports, 10)
    page = request.GET.get('page', 1)
    reports = paginator.get_page(page)
    
    if request.headers.get('HX-Request'):
        return render(request, 'reports/partials/report_list.html', {'reports': reports})
    
    return render(request, 'reports/my_reports.html', {'reports': reports})


@login_required
def report_history(request, pk):
    """Get report activity history (HTMX)"""
    report = get_object_or_404(Report, pk=pk)
    comments = report.comments.all()
    
    return render(request, 'reports/partials/report_history.html', {
        'report': report,
        'comments': comments,
    })


def api_reports_geojson(request):
    """API endpoint for map markers (GeoJSON)"""
    reports = Report.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).select_related('issue_type', 'barangay')
    
    features = []
    for report in reports:
        features.append({
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [report.longitude, report.latitude]
            },
            'properties': {
                'id': report.id,
                'title': report.title,
                'description': report.description[:150] + '...' if len(report.description) > 150 else report.description,
                'status': report.status,
                'status_display': report.get_status_display(),
                'priority': report.priority,
                'issue_type': report.issue_type.name,
                'issue_type_icon': report.issue_type.icon,
                'barangay': report.barangay.name if report.barangay else '',
                'photo_url': report.photo.url if report.photo else None,
                'created_at': report.created_at.isoformat(),
                'address_details': report.address_details or '',
            }
        })
    
    return JsonResponse({
        'type': 'FeatureCollection',
        'features': features
    })


@login_required
def reports_map(request):
    """Interactive map view of all reports"""
    return render(request, 'reports/reports_map.html')
