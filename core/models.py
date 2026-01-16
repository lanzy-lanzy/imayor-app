"""
Core app models - Custom User with RBAC for iMayor
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class Department(models.Model):
    """Municipal departments that handle reports"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)
    head_name = models.CharField(max_length=100, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Barangay(models.Model):
    """Barangays (villages) within Dumingag municipality"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    captain_name = models.CharField(max_length=100, blank=True)
    population = models.PositiveIntegerField(default=0)
    latitude = models.FloatField(default=7.8500)  # Dumingag center
    longitude = models.FloatField(default=123.3500)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Barangays'
    
    def __str__(self):
        return self.name


class User(AbstractUser):
    """Custom User model with role-based access control"""
    
    class Role(models.TextChoices):
        CITIZEN = 'CITIZEN', 'Citizen'
        DEPARTMENT = 'DEPARTMENT', 'Department Staff'
        MAYOR = 'MAYOR', 'Mayor'
        ADMIN = 'ADMIN', 'System Admin'
    
    class Theme(models.TextChoices):
        CLASSIC = 'classic', 'Classic Government'
        SERVICE_GREEN = 'service-green', 'Service Green'
        MODERN_LIGHT = 'modern-light', 'Modern Light'
        DARK = 'dark', 'Dark Mode'
        HIGH_CONTRAST = 'high-contrast', 'High Contrast'
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CITIZEN
    )
    theme = models.CharField(
        max_length=20,
        choices=Theme.choices,
        default=Theme.CLASSIC
    )
    phone = models.CharField(max_length=20, blank=True)
    barangay = models.ForeignKey(
        Barangay,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='residents'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff'
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
    
    @property
    def is_citizen(self):
        return self.role == self.Role.CITIZEN
    
    @property
    def is_department_staff(self):
        return self.role == self.Role.DEPARTMENT
    
    @property
    def is_mayor(self):
        return self.role == self.Role.MAYOR
    
    @property
    def is_system_admin(self):
        return self.role == self.Role.ADMIN


class ActivityLog(models.Model):
    """Track user activities for audit"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activities')
    action = models.CharField(max_length=100)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.action}"


class Notification(models.Model):
    """Notification system for all user types"""
    
    class NotificationType(models.TextChoices):
        # Report-related notifications
        NEW_REPORT = 'NEW_REPORT', 'New Report Submitted'
        REPORT_ASSIGNED = 'REPORT_ASSIGNED', 'Report Assigned'
        REPORT_STATUS_CHANGED = 'REPORT_STATUS_CHANGED', 'Report Status Changed'
        REPORT_RESOLVED = 'REPORT_RESOLVED', 'Report Resolved'
        REPORT_REJECTED = 'REPORT_REJECTED', 'Report Rejected'
        
        # Comment-related notifications
        NEW_COMMENT = 'NEW_COMMENT', 'New Comment'
        COMMENT_REPLY = 'COMMENT_REPLY', 'Comment Reply'
        DEPARTMENT_RESPONSE = 'DEPARTMENT_RESPONSE', 'Department Response'
        
        # System notifications
        SYSTEM_ALERT = 'SYSTEM_ALERT', 'System Alert'
        REMINDER = 'REMINDER', 'Reminder'
    
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        NORMAL = 'NORMAL', 'Normal'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'
    
    # Recipient of the notification
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    
    # Notification details
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM_ALERT
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.NORMAL
    )
    
    # Related objects (optional - for linking to reports/comments)
    related_report_id = models.PositiveIntegerField(null=True, blank=True)
    related_comment_id = models.PositiveIntegerField(null=True, blank=True)
    
    # Actor who triggered the notification (optional)
    actor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='triggered_notifications'
    )
    
    # Status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # URL to navigate to when clicked
    action_url = models.CharField(max_length=500, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['recipient', 'created_at']),
            models.Index(fields=['notification_type']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"
    
    def mark_as_read(self):
        """Mark the notification as read"""
        if not self.is_read:
            from django.utils import timezone
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    @property
    def icon(self):
        """Return appropriate icon based on notification type"""
        icons = {
            'NEW_REPORT': 'document-add',
            'REPORT_ASSIGNED': 'user-add',
            'REPORT_STATUS_CHANGED': 'refresh',
            'REPORT_RESOLVED': 'check-circle',
            'REPORT_REJECTED': 'x-circle',
            'NEW_COMMENT': 'chat-alt',
            'COMMENT_REPLY': 'reply',
            'DEPARTMENT_RESPONSE': 'office-building',
            'SYSTEM_ALERT': 'bell',
            'REMINDER': 'clock',
        }
        return icons.get(self.notification_type, 'bell')
    
    @property
    def color(self):
        """Return appropriate color based on notification type/priority"""
        if self.priority == 'URGENT':
            return 'red'
        if self.priority == 'HIGH':
            return 'orange'
        
        colors = {
            'NEW_REPORT': 'blue',
            'REPORT_ASSIGNED': 'purple',
            'REPORT_STATUS_CHANGED': 'yellow',
            'REPORT_RESOLVED': 'green',
            'REPORT_REJECTED': 'red',
            'NEW_COMMENT': 'indigo',
            'COMMENT_REPLY': 'cyan',
            'DEPARTMENT_RESPONSE': 'teal',
            'SYSTEM_ALERT': 'gray',
            'REMINDER': 'amber',
        }
        return colors.get(self.notification_type, 'gray')
    
    @classmethod
    def create_notification(cls, recipient, notification_type, title, message, 
                          actor=None, related_report_id=None, related_comment_id=None,
                          priority='NORMAL', action_url=''):
        """Helper method to create notifications"""
        return cls.objects.create(
            recipient=recipient,
            notification_type=notification_type,
            title=title,
            message=message,
            actor=actor,
            related_report_id=related_report_id,
            related_comment_id=related_comment_id,
            priority=priority,
            action_url=action_url
        )
    
    @classmethod
    def get_unread_count(cls, user):
        """Get count of unread notifications for a user"""
        return cls.objects.filter(recipient=user, is_read=False).count()
    
    @classmethod
    def get_recent_notifications(cls, user, limit=10):
        """Get recent notifications for a user"""
        return cls.objects.filter(recipient=user).select_related('actor')[:limit]
