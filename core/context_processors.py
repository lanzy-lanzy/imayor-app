"""
Context processors for the core app
Provides notification data to all templates
"""
from .models import Notification


def notifications(request):
    """
    Context processor that provides notification data to all templates.
    Returns:
        - notifications: List of recent notifications (up to 10)
        - unread_notifications_count: Count of unread notifications
        - has_unread_notifications: Boolean indicating if there are unread notifications
    """
    if request.user.is_authenticated:
        unread_count = Notification.get_unread_count(request.user)
        recent_notifications = Notification.get_recent_notifications(request.user, limit=10)
        
        return {
            'notifications': recent_notifications,
            'unread_notifications_count': unread_count,
            'has_unread_notifications': unread_count > 0,
        }
    
    return {
        'notifications': [],
        'unread_notifications_count': 0,
        'has_unread_notifications': False,
    }
