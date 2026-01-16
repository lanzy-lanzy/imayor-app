from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.db.models import Count, Q
from django.utils import timezone
from django.core.paginator import Paginator
from django.conf import settings
from datetime import timedelta
import json

from reports.models import Report, IssueType
from core.models import User, Department, Barangay, ActivityLog
from .models import AIConversation, AccomplishmentReport
from .ai_service import AIService


def role_required(*roles):
    """Decorator to check user role"""
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('core:login')
            if request.user.role not in roles:
                return HttpResponse('Unauthorized', status=403)
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def mayor_dashboard(request):
    """Mayor's executive dashboard with analytics"""
    now = timezone.now()
    last_30_days = now - timedelta(days=30)
    
    reports = Report.objects.all()
    
    # Overall stats
    stats = {
        'total': reports.count(),
        'pending': reports.filter(status=Report.Status.PENDING).count(),
        'in_progress': reports.filter(status=Report.Status.IN_PROGRESS).count(),
        'resolved': reports.filter(status=Report.Status.RESOLVED).count(),
        'this_month': reports.filter(created_at__gte=last_30_days).count(),
    }
    
    # Calculate resolution rate
    if stats['total'] > 0:
        stats['resolution_rate'] = round((stats['resolved'] / stats['total']) * 100, 1)
    else:
        stats['resolution_rate'] = 0
    
    # Reports by barangay (for heatmap)
    by_barangay = list(Barangay.objects.annotate(
        report_count=Count('reports'),
        pending_count=Count('reports', filter=Q(reports__status=Report.Status.PENDING))
    ).values('id', 'name', 'latitude', 'longitude', 'report_count', 'pending_count'))
    
    # Department leaderboard
    departments = Department.objects.annotate(
        total_reports=Count('assigned_reports'),
        resolved_reports=Count('assigned_reports', filter=Q(assigned_reports__status=Report.Status.RESOLVED))
    ).order_by('-resolved_reports')
    
    # Issue type distribution
    issue_distribution = list(reports.values('issue_type__name').annotate(
        count=Count('id')
    ).order_by('-count')[:6])
    
    # Recent activity
    recent_reports = reports.order_by('-created_at')[:10]
    
    # AI conversation history
    ai_history = AIConversation.objects.filter(user=request.user)[:5]
    
    return render(request, 'dashboard/mayor_dashboard.html', {
        'stats': stats,
        'by_barangay': json.dumps(by_barangay),
        'departments': departments,
        'issue_distribution': json.dumps(issue_distribution),
        'recent_reports': recent_reports,
        'ai_history': ai_history,
    })


@login_required
@role_required(User.Role.DEPARTMENT, User.Role.ADMIN)
def department_dashboard(request):
    """Department staff dashboard"""
    user = request.user
    department = user.department
    
    if not department:
        return render(request, 'dashboard/no_department.html')
    
    reports = Report.objects.filter(assigned_department=department)
    
    # Stats
    stats = {
        'total': reports.count(),
        'pending': reports.filter(status=Report.Status.PENDING).count(),
        'in_progress': reports.filter(status=Report.Status.IN_PROGRESS).count(),
        'resolved': reports.filter(status=Report.Status.RESOLVED).count(),
    }
    
    # Get reports to work on
    pending_reports = reports.filter(
        status__in=[Report.Status.PENDING, Report.Status.IN_PROGRESS]
    ).order_by('-priority', '-created_at')[:20]
    
    return render(request, 'dashboard/department_dashboard.html', {
        'department': department,
        'stats': stats,
        'pending_reports': pending_reports,
    })


@login_required
@role_required(User.Role.DEPARTMENT, User.Role.ADMIN)
def department_reports(request):
    """List all department reports with filtering"""
    user = request.user
    department = user.department
    
    reports = Report.objects.filter(assigned_department=department)
    
    # Filters
    status = request.GET.get('status')
    priority = request.GET.get('priority')
    
    if status:
        reports = reports.filter(status=status)
    if priority:
        reports = reports.filter(priority=priority)
    
    paginator = Paginator(reports, 15)
    page = request.GET.get('page', 1)
    reports = paginator.get_page(page)
    
    if request.headers.get('HX-Request'):
        return render(request, 'dashboard/partials/department_report_list.html', {'reports': reports})
    
    return render(request, 'dashboard/department_reports.html', {
        'reports': reports,
        'department': department,
    })


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def ai_chat(request):
    """AI assistant endpoint for mayor (HTMX)"""
    if request.method == 'POST':
        question = request.POST.get('question', '')
        
        if not question.strip():
            return HttpResponse('<div class="text-red-500">Please enter a question.</div>')
        
        # Process with AI service
        ai_service = AIService()
        answer = ai_service.process_question(question)
        
        # Save conversation
        conversation = AIConversation.objects.create(
            user=request.user,
            question=question,
            answer=answer
        )
        
        # Return formatted response
        return render(request, 'dashboard/partials/ai_response.html', {
            'conversation': conversation
        })
    
    return HttpResponse('Method not allowed', status=405)


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def analytics_data(request):
    """API endpoint for dashboard charts"""
    now = timezone.now()
    
    # Daily reports for last 30 days
    daily_data = []
    for i in range(30, -1, -1):
        date = now - timedelta(days=i)
        count = Report.objects.filter(
            created_at__date=date.date()
        ).count()
        daily_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'count': count
        })
    
    # Status distribution
    status_data = {
        'pending': Report.objects.filter(status=Report.Status.PENDING).count(),
        'in_progress': Report.objects.filter(status=Report.Status.IN_PROGRESS).count(),
        'resolved': Report.objects.filter(status=Report.Status.RESOLVED).count(),
        'rejected': Report.objects.filter(status=Report.Status.REJECTED).count(),
    }
    
    return JsonResponse({
        'daily': daily_data,
        'status': status_data,
    })


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def heatmap_data(request):
    """API endpoint for barangay heatmap"""
    barangays = Barangay.objects.annotate(
        report_count=Count('reports'),
        pending_count=Count('reports', filter=Q(reports__status=Report.Status.PENDING)),
        resolved_count=Count('reports', filter=Q(reports__status=Report.Status.RESOLVED)),
    ).values('id', 'name', 'latitude', 'longitude', 'report_count', 'pending_count', 'resolved_count')
    
    return JsonResponse(list(barangays), safe=False)


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def generate_report(request):
    """Generate accomplishment report"""
    if request.method == 'POST':
        ai_service = AIService()
        context = ai_service.get_analytics_context()
        content = ai_service._generate_accomplishment(context)
        
        now = timezone.now()
        report = AccomplishmentReport.objects.create(
            title=f"Accomplishment Report - {now.strftime('%B %Y')}",
            content=content,
            period_start=now - timedelta(days=30),
            period_end=now,
            generated_by=request.user
        )
        
        if request.headers.get('HX-Request'):
            return render(request, 'dashboard/partials/accomplishment_report.html', {'report': report})
        
        return redirect('dashboard:mayor')
    
    return HttpResponse('Method not allowed', status=405)


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def ai_chat_page(request):
    """Modern AI Chat page for mayor"""
    reports = Report.objects.all()
    
    # Stats for sidebar
    stats = {
        'total': reports.count(),
        'pending': reports.filter(status=Report.Status.PENDING).count(),
        'in_progress': reports.filter(status=Report.Status.IN_PROGRESS).count(),
        'resolved': reports.filter(status=Report.Status.RESOLVED).count(),
    }
    
    # Check if API key is configured
    api_configured = bool(getattr(settings, 'GEMINI_API_KEY', ''))
    
    # Get recent conversations
    recent_conversations = AIConversation.objects.filter(user=request.user).order_by('-created_at')[:10]
    
    # Get conversation history for display (most recent first, then reverse for chat order)
    conversations = list(AIConversation.objects.filter(user=request.user).order_by('-created_at')[:20])
    conversations.reverse()
    
    return render(request, 'dashboard/ai_chat.html', {
        'stats': stats,
        'api_configured': api_configured,
        'conversations': conversations,
        'recent_conversations': recent_conversations[:5],
    })


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def ai_chat_api(request):
    """API endpoint for AI chat (JSON response)"""
    if request.method == 'POST':
        question = request.POST.get('question', '').strip()
        
        if not question:
            return JsonResponse({'error': 'Please enter a question.'}, status=400)
        
        # Check API key
        if not getattr(settings, 'GEMINI_API_KEY', ''):
            return JsonResponse({
                'error': 'Gemini API key not configured. Please set the GEMINI_API_KEY environment variable.',
                'answer': '**API Key Required**\n\nThe Gemini API key is not configured. Please set the `GEMINI_API_KEY` environment variable to enable AI features.\n\nGet your free API key at: [Google AI Studio](https://makersuite.google.com/app/apikey)'
            })
        
        # Process with AI service
        ai_service = AIService()
        answer = ai_service.process_question(question)
        
        # Save conversation
        conversation = AIConversation.objects.create(
            user=request.user,
            question=question,
            answer=answer
        )
        
        return JsonResponse({
            'success': True,
            'answer': answer,
            'conversation_id': conversation.id,
            'timestamp': conversation.created_at.isoformat()
        })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)


@login_required
@role_required(User.Role.MAYOR, User.Role.ADMIN)
def clear_ai_history(request):
    """Clear AI conversation history"""
    if request.method == 'POST':
        AIConversation.objects.filter(user=request.user).delete()
        return redirect('dashboard:ai_chat_page')
    return HttpResponse('Method not allowed', status=405)
