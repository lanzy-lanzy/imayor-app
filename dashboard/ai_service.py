"""
AI Service for iMayor - Handles AI-powered insights
"""
import json
from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from reports.models import Report
from core.models import Barangay, Department


class AIService:
    """AI-powered analytics and chat service"""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
    
    def get_analytics_context(self):
        """Gather current analytics data for AI context"""
        now = timezone.now()
        last_30_days = now - timedelta(days=30)
        last_7_days = now - timedelta(days=7)
        
        reports = Report.objects.all()
        recent_reports = reports.filter(created_at__gte=last_30_days)
        
        # Overall stats
        stats = {
            'total_reports': reports.count(),
            'total_pending': reports.filter(status=Report.Status.PENDING).count(),
            'total_in_progress': reports.filter(status=Report.Status.IN_PROGRESS).count(),
            'total_resolved': reports.filter(status=Report.Status.RESOLVED).count(),
            'reports_last_30_days': recent_reports.count(),
            'reports_last_7_days': reports.filter(created_at__gte=last_7_days).count(),
        }
        
        # By barangay
        by_barangay = list(reports.values('barangay__name').annotate(
            count=Count('id')
        ).order_by('-count')[:10])
        
        # By issue type
        by_issue = list(reports.values('issue_type__name').annotate(
            count=Count('id')
        ).order_by('-count')[:10])
        
        # By department performance
        dept_performance = list(Report.objects.filter(
            assigned_department__isnull=False
        ).values('assigned_department__name').annotate(
            total=Count('id'),
            resolved=Count('id', filter=Q(status=Report.Status.RESOLVED)),
            pending=Count('id', filter=Q(status=Report.Status.PENDING))
        ).order_by('-total'))
        
        # Unresolved urgent reports
        urgent_pending = list(reports.filter(
            status__in=[Report.Status.PENDING, Report.Status.IN_PROGRESS],
            priority=Report.Priority.URGENT
        ).values('id', 'title', 'issue_type__name', 'barangay__name', 'created_at')[:10])
        
        return {
            'stats': stats,
            'by_barangay': by_barangay,
            'by_issue': by_issue,
            'dept_performance': dept_performance,
            'urgent_pending': urgent_pending,
            'generated_at': now.isoformat(),
        }
    
    def process_question(self, question):
        """Process a question and generate AI response"""
        context = self.get_analytics_context()
        
        # Build response based on question keywords
        question_lower = question.lower()
        
        if 'unresolved' in question_lower or 'pending' in question_lower:
            return self._summarize_unresolved(context)
        elif 'accomplishment' in question_lower or 'report' in question_lower:
            return self._generate_accomplishment(context)
        elif 'department' in question_lower or 'performance' in question_lower:
            return self._department_analysis(context)
        elif 'barangay' in question_lower or 'area' in question_lower:
            return self._barangay_analysis(context)
        else:
            return self._general_summary(context)
    
    def _summarize_unresolved(self, context):
        """Summarize unresolved complaints"""
        stats = context['stats']
        urgent = context['urgent_pending']
        
        response = f"""## Unresolved Complaints Summary

**Current Status:**
- Total Pending: {stats['total_pending']} reports
- In Progress: {stats['total_in_progress']} reports
- Resolution Rate: {self._calc_rate(stats['total_resolved'], stats['total_reports'])}%

**Urgent Pending Issues:**
"""
        for item in urgent[:5]:
            response += f"- #{item['id']}: {item['title']} ({item['barangay__name']})\n"
        
        if not urgent:
            response += "No urgent pending issues at this time.\n"
        
        response += f"""
**Recommendations:**
1. Prioritize the {len(urgent)} urgent cases listed above
2. Focus on barangays with highest pending counts
3. Review department workload distribution
"""
        return response
    
    def _generate_accomplishment(self, context):
        """Generate accomplishment report"""
        stats = context['stats']
        by_dept = context['dept_performance']
        
        response = f"""## Municipal Accomplishment Report
**Period:** Last 30 Days
**Generated:** {timezone.now().strftime('%B %d, %Y')}

### Executive Summary
The Municipality of Dumingag has processed **{stats['reports_last_30_days']}** citizen reports in the last 30 days, with **{stats['total_resolved']}** total resolved cases.

### Key Metrics
| Metric | Value |
|--------|-------|
| Total Reports | {stats['total_reports']} |
| Resolved | {stats['total_resolved']} |
| In Progress | {stats['total_in_progress']} |
| Pending | {stats['total_pending']} |
| Resolution Rate | {self._calc_rate(stats['total_resolved'], stats['total_reports'])}% |

### Department Performance
"""
        for dept in by_dept[:5]:
            rate = self._calc_rate(dept['resolved'], dept['total'])
            response += f"- **{dept['assigned_department__name']}**: {dept['resolved']}/{dept['total']} resolved ({rate}%)\n"
        
        response += """
### Conclusion
The municipal government continues to address citizen concerns efficiently. Continued focus on timely resolution will improve citizen satisfaction.
"""
        return response
    
    def _department_analysis(self, context):
        """Analyze department performance"""
        by_dept = context['dept_performance']
        
        response = "## Department Performance Analysis\n\n"
        
        for dept in by_dept:
            rate = self._calc_rate(dept['resolved'], dept['total'])
            status = "Excellent" if rate >= 80 else "Good" if rate >= 60 else "Needs Improvement"
            response += f"""### {dept['assigned_department__name']}
- Total Assigned: {dept['total']}
- Resolved: {dept['resolved']}
- Pending: {dept['pending']}
- Resolution Rate: {rate}%
- Status: **{status}**

"""
        return response
    
    def _barangay_analysis(self, context):
        """Analyze issues by barangay"""
        by_barangay = context['by_barangay']
        
        response = "## Barangay Issue Analysis\n\n"
        response += "### Reports by Barangay (Top 10)\n\n"
        
        for brgy in by_barangay:
            response += f"- **{brgy['barangay__name']}**: {brgy['count']} reports\n"
        
        response += """
### Insights
Focus resources on barangays with highest report counts for maximum impact.
"""
        return response
    
    def _general_summary(self, context):
        """General municipal summary"""
        stats = context['stats']
        
        return f"""## Municipal Dashboard Summary

**Overall Statistics:**
- Total Reports Received: {stats['total_reports']}
- Resolved: {stats['total_resolved']} ({self._calc_rate(stats['total_resolved'], stats['total_reports'])}%)
- In Progress: {stats['total_in_progress']}
- Pending: {stats['total_pending']}

**Recent Activity:**
- Reports (Last 7 days): {stats['reports_last_7_days']}
- Reports (Last 30 days): {stats['reports_last_30_days']}

**How can I help you?**
Try asking:
- "Summarize unresolved complaints"
- "Generate accomplishment report"
- "Show department performance"
- "Analyze barangay issues"
"""
    
    def _calc_rate(self, part, total):
        """Calculate percentage rate"""
        if total == 0:
            return 0
        return round((part / total) * 100, 1)
