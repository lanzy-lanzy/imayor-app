from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.utils import timezone
from .forms import CitizenRegistrationForm, CustomLoginForm, UserProfileForm
from .models import User, ActivityLog, Notification


class CustomLoginView(LoginView):
    """Custom login view"""
    form_class = CustomLoginForm
    template_name = 'core/login.html'
    
    def form_valid(self, form):
        response = super().form_valid(form)
        ActivityLog.objects.create(
            user=self.request.user,
            action='LOGIN',
            description=f'User logged in successfully',
            ip_address=self.request.META.get('REMOTE_ADDR')
        )
        return response


def register_view(request):
    """Citizen registration view"""
    if request.method == 'POST':
        form = CitizenRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful! Welcome to iMayor.')
            return redirect('core:home')
    else:
        form = CitizenRegistrationForm()
    return render(request, 'core/register.html', {'form': form})


def logout_view(request):
    """Logout view"""
    if request.user.is_authenticated:
        ActivityLog.objects.create(
            user=request.user,
            action='LOGOUT',
            description='User logged out',
            ip_address=request.META.get('REMOTE_ADDR')
        )
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('core:login')


@login_required
def home_view(request):
    """Home view - redirects based on user role"""
    user = request.user
    if user.is_mayor:
        return redirect('dashboard:mayor')
    elif user.is_department_staff:
        return redirect('dashboard:department')
    else:
        return redirect('reports:citizen_dashboard')


@login_required
def profile_view(request):
    """User profile view"""
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            if request.headers.get('HX-Request'):
                return HttpResponse('<div class="text-green-600">Profile updated!</div>')
            return redirect('core:profile')
    else:
        form = UserProfileForm(instance=request.user)
    return render(request, 'core/profile.html', {'form': form})


def landing_view(request):
    """Public landing page"""
    if request.user.is_authenticated:
        return redirect('core:home')
    return render(request, 'core/landing.html')


@login_required
@require_POST
def set_theme_view(request):
    """Set user theme preference via HTMX"""
    theme = request.POST.get('theme', 'classic')
    
    # Validate theme choice
    valid_themes = [choice[0] for choice in User.Theme.choices]
    if theme not in valid_themes:
        theme = 'classic'
    
    # Update user preference
    request.user.theme = theme
    request.user.save(update_fields=['theme'])
    
    # Log the activity
    ActivityLog.objects.create(
        user=request.user,
        action='THEME_CHANGE',
        description=f'Changed theme to {theme}',
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    # Return empty response for HTMX (theme applied via JS)
    response = HttpResponse(status=204)
    response['HX-Trigger'] = 'themeChanged'
    return response


# ============================================
# Notification Views
# ============================================

@login_required
def notifications_view(request):
    """View all notifications with pagination"""
    notifications_list = Notification.objects.filter(
        recipient=request.user
    ).select_related('actor').order_by('-created_at')
    
    # Filter by read/unread status
    filter_status = request.GET.get('status', 'all')
    if filter_status == 'unread':
        notifications_list = notifications_list.filter(is_read=False)
    elif filter_status == 'read':
        notifications_list = notifications_list.filter(is_read=True)
    
    # Filter by notification type
    filter_type = request.GET.get('type', 'all')
    if filter_type != 'all':
        notifications_list = notifications_list.filter(notification_type=filter_type)
    
    # Pagination
    paginator = Paginator(notifications_list, 20)
    page_number = request.GET.get('page', 1)
    notifications = paginator.get_page(page_number)
    
    # Get notification type choices for filter dropdown
    notification_types = Notification.NotificationType.choices
    
    context = {
        'notifications_page': notifications,
        'filter_status': filter_status,
        'filter_type': filter_type,
        'notification_types': notification_types,
        'unread_count': Notification.get_unread_count(request.user),
    }
    
    return render(request, 'core/notifications.html', context)


@login_required
def notification_dropdown(request):
    """HTMX endpoint for notification dropdown content"""
    notifications = Notification.get_recent_notifications(request.user, limit=10)
    unread_count = Notification.get_unread_count(request.user)
    
    return render(request, 'core/partials/notification_dropdown.html', {
        'notifications': notifications,
        'unread_count': unread_count,
    })


@login_required
@require_POST
def mark_notification_read(request, pk):
    """Mark a single notification as read"""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.mark_as_read()
    
    if request.headers.get('HX-Request'):
        # Return updated unread count for badge
        unread_count = Notification.get_unread_count(request.user)
        return render(request, 'core/partials/notification_item.html', {
            'notification': notification,
            'unread_count': unread_count,
        })
    
    # Redirect to action URL if provided
    if notification.action_url:
        return redirect(notification.action_url)
    
    return redirect('core:notifications')


@login_required
@require_POST
def mark_all_notifications_read(request):
    """Mark all notifications as read for the current user"""
    Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True, read_at=timezone.now())
    
    if request.headers.get('HX-Request'):
        # Return empty response with trigger to update badge
        response = HttpResponse('')
        response['HX-Trigger'] = 'notificationsUpdated'
        return response
    
    messages.success(request, 'All notifications marked as read.')
    return redirect('core:notifications')


@login_required
@require_POST
def delete_notification(request, pk):
    """Delete a notification"""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.delete()
    
    if request.headers.get('HX-Request'):
        # Return empty for HTMX to remove the element
        response = HttpResponse('')
        response['HX-Trigger'] = 'notificationDeleted'
        return response
    
    messages.success(request, 'Notification deleted.')
    return redirect('core:notifications')


@login_required
@require_POST
def clear_all_notifications(request):
    """Clear all notifications for the current user"""
    Notification.objects.filter(recipient=request.user).delete()
    
    if request.headers.get('HX-Request'):
        response = HttpResponse('<p class="text-center text-gray-500 py-8">No notifications</p>')
        response['HX-Trigger'] = 'notificationsCleared'
        return response
    
    messages.success(request, 'All notifications cleared.')
    return redirect('core:notifications')


@login_required
def notification_count_api(request):
    """API endpoint to get unread notification count (for polling/updating badge)"""
    unread_count = Notification.get_unread_count(request.user)
    return JsonResponse({'count': unread_count})


@login_required
def notification_badge(request):
    """HTMX endpoint to update notification badge"""
    unread_count = Notification.get_unread_count(request.user)
    if unread_count > 0:
        badge_text = str(unread_count) if unread_count <= 99 else '99+'
        return HttpResponse(f'''
            <span class="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-red-500 text-white text-xs flex items-center justify-center font-medium animate-pulse">
                {badge_text}
            </span>
        ''')
    return HttpResponse('')
