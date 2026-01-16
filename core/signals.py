"""
Django signals for automatic notification creation
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.urls import reverse


def create_report_notifications(report, created=False, status_changed=False, old_status=None):
    """
    Create notifications for report-related events.
    Called from reports app when a report is created or updated.
    """
    from core.models import Notification, User
    
    if created:
        # New report submitted - notify Mayor and assigned department
        
        # Notify all mayors about new reports
        mayors = User.objects.filter(role=User.Role.MAYOR)
        for mayor in mayors:
            Notification.create_notification(
                recipient=mayor,
                notification_type='NEW_REPORT',
                title=f'New Report: {report.title}',
                message=f'A new report has been submitted by {report.reporter.get_full_name() or report.reporter.username} in {report.barangay.name if report.barangay else "Unknown location"}.',
                actor=report.reporter,
                related_report_id=report.id,
                priority='NORMAL' if report.priority in ['LOW', 'MEDIUM'] else 'HIGH',
                action_url=reverse('reports:detail', kwargs={'pk': report.id})
            )
        
        # Notify department staff if assigned
        if report.assigned_department:
            dept_staff = User.objects.filter(
                role=User.Role.DEPARTMENT,
                department=report.assigned_department
            )
            for staff in dept_staff:
                Notification.create_notification(
                    recipient=staff,
                    notification_type='REPORT_ASSIGNED',
                    title=f'New Report Assigned: {report.title}',
                    message=f'A new {report.issue_type.name} report has been assigned to your department.',
                    actor=report.reporter,
                    related_report_id=report.id,
                    priority='NORMAL' if report.priority in ['LOW', 'MEDIUM'] else 'HIGH',
                    action_url=reverse('reports:detail', kwargs={'pk': report.id})
                )
    
    elif status_changed and old_status:
        # Status changed - notify the citizen reporter
        status_messages = {
            'IN_PROGRESS': f'Your report "{report.title}" is now being processed.',
            'RESOLVED': f'Your report "{report.title}" has been resolved!',
            'REJECTED': f'Your report "{report.title}" has been rejected.',
        }
        
        notification_types = {
            'IN_PROGRESS': 'REPORT_STATUS_CHANGED',
            'RESOLVED': 'REPORT_RESOLVED',
            'REJECTED': 'REPORT_REJECTED',
        }
        
        if report.status in status_messages:
            Notification.create_notification(
                recipient=report.reporter,
                notification_type=notification_types.get(report.status, 'REPORT_STATUS_CHANGED'),
                title=f'Report Status Updated',
                message=status_messages[report.status],
                related_report_id=report.id,
                priority='NORMAL',
                action_url=reverse('reports:detail', kwargs={'pk': report.id})
            )


def create_comment_notifications(comment):
    """
    Create notifications for comment-related events.
    Called from reports app when a comment is created.
    """
    from core.models import Notification, User
    
    report = comment.report
    author = comment.author
    
    # Don't notify if it's an internal comment and recipient is citizen
    is_internal = comment.is_internal
    
    # If author is department staff or mayor - notify the citizen (unless internal)
    if author.role in [User.Role.DEPARTMENT, User.Role.MAYOR] and not is_internal:
        if author != report.reporter:  # Don't notify yourself
            notification_type = 'DEPARTMENT_RESPONSE' if author.is_department_staff else 'COMMENT_REPLY'
            Notification.create_notification(
                recipient=report.reporter,
                notification_type=notification_type,
                title=f'New Response on Your Report',
                message=f'{author.get_full_name() or author.username} responded to your report "{report.title}".',
                actor=author,
                related_report_id=report.id,
                related_comment_id=comment.id,
                priority='NORMAL',
                action_url=reverse('reports:detail', kwargs={'pk': report.id})
            )
    
    # If author is citizen - notify department staff and mayor
    elif author.role == User.Role.CITIZEN:
        # Notify assigned department staff
        if report.assigned_department:
            dept_staff = User.objects.filter(
                role=User.Role.DEPARTMENT,
                department=report.assigned_department
            ).exclude(id=author.id)
            
            for staff in dept_staff:
                Notification.create_notification(
                    recipient=staff,
                    notification_type='NEW_COMMENT',
                    title=f'New Comment on Report #{report.id}',
                    message=f'{author.get_full_name() or author.username} commented on report "{report.title}".',
                    actor=author,
                    related_report_id=report.id,
                    related_comment_id=comment.id,
                    priority='NORMAL',
                    action_url=reverse('reports:detail', kwargs={'pk': report.id})
                )
        
        # Notify mayors about citizen comments
        mayors = User.objects.filter(role=User.Role.MAYOR)
        for mayor in mayors:
            Notification.create_notification(
                recipient=mayor,
                notification_type='NEW_COMMENT',
                title=f'Citizen Comment on Report #{report.id}',
                message=f'{author.get_full_name() or author.username} commented: "{comment.content[:100]}..."' if len(comment.content) > 100 else f'{author.get_full_name() or author.username} commented: "{comment.content}"',
                actor=author,
                related_report_id=report.id,
                related_comment_id=comment.id,
                priority='NORMAL',
                action_url=reverse('reports:detail', kwargs={'pk': report.id})
            )
    
    # If department staff comments - notify mayor
    elif author.role == User.Role.DEPARTMENT:
        mayors = User.objects.filter(role=User.Role.MAYOR)
        for mayor in mayors:
            Notification.create_notification(
                recipient=mayor,
                notification_type='DEPARTMENT_RESPONSE',
                title=f'Department Response on Report #{report.id}',
                message=f'{author.department.name if author.department else "Staff"} responded to report "{report.title}".',
                actor=author,
                related_report_id=report.id,
                related_comment_id=comment.id,
                priority='NORMAL',
                action_url=reverse('reports:detail', kwargs={'pk': report.id})
            )


def create_assignment_notification(report, assigned_by=None):
    """
    Create notification when a report is assigned to a department.
    """
    from core.models import Notification, User
    
    if report.assigned_department:
        dept_staff = User.objects.filter(
            role=User.Role.DEPARTMENT,
            department=report.assigned_department
        )
        
        for staff in dept_staff:
            Notification.create_notification(
                recipient=staff,
                notification_type='REPORT_ASSIGNED',
                title=f'Report Assigned to Your Department',
                message=f'Report "{report.title}" has been assigned to {report.assigned_department.name}.',
                actor=assigned_by,
                related_report_id=report.id,
                priority='HIGH' if report.priority in ['HIGH', 'URGENT'] else 'NORMAL',
                action_url=reverse('reports:detail', kwargs={'pk': report.id})
            )
