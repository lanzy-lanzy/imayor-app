"""
AI Service for iMayor - Handles AI-powered insights using Gemini
"""
import json
import requests
from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from reports.models import Report
from core.models import Barangay, Department


class AIService:
    """AI-powered analytics and chat service using Google Gemini"""
    
    def __init__(self):
        self.api_key = getattr(settings, 'GEMINI_API_KEY', '')
        self.model = getattr(settings, 'GEMINI_MODEL', '')
        self.has_api_key = bool(self.api_key)
        self.GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
    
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
        """Process a question and generate AI response using Gemini"""
        context = self.get_analytics_context()
        
        # If API key is available, use Gemini
        if self.has_api_key:
            return self._call_gemini(question, context)
        
        # Fallback to rule-based responses
        return self._fallback_response(question, context)
    
    def _call_gemini(self, question, context):
        """Call Gemini API with context and question"""
        
        # Build the system prompt with context
        system_prompt = f"""You are an AI assistant for the Municipal Government of Dumingag, Philippines. 
You help the Mayor and administrators analyze citizen reports and municipal data.

CURRENT MUNICIPAL DATA:
- Total Reports: {context['stats']['total_reports']}
- Pending Reports: {context['stats']['total_pending']}
- In Progress: {context['stats']['total_in_progress']}
- Resolved: {context['stats']['total_resolved']}
- Reports (Last 7 days): {context['stats']['reports_last_7_days']}
- Reports (Last 30 days): {context['stats']['reports_last_30_days']}

REPORTS BY BARANGAY (Top 10):
{json.dumps(context['by_barangay'], indent=2)}

REPORTS BY ISSUE TYPE (Top 10):
{json.dumps(context['by_issue'], indent=2)}

DEPARTMENT PERFORMANCE:
{json.dumps(context['dept_performance'], indent=2)}

URGENT PENDING ISSUES:
{json.dumps(context['urgent_pending'], indent=2, default=str)}

INSTRUCTIONS:
- Provide clear, actionable insights
- Use markdown formatting for better readability
- Include specific numbers and percentages when relevant
- Be professional and concise
- If asked for reports, format data in tables when appropriate
- Provide recommendations when analyzing data
- If the question is unrelated to municipal data, politely redirect to relevant topics

Respond to the user's question based on this data."""

        try:
            response = requests.post(
                f"{self.GEMINI_API_URL}?key={self.api_key}",
                json={
                    "contents": [
                        {
                            "parts": [
                                {"text": system_prompt},
                                {"text": f"User Question: {question}"}
                            ]
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.7,
                        "topK": 40,
                        "topP": 0.95,
                        "maxOutputTokens": 2048,
                    },
                    "safetySettings": [
                        {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
                        {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
                        {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
                        {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"}
                    ]
                },
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'candidates' in data and len(data['candidates']) > 0:
                    candidate = data['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        return candidate['content']['parts'][0]['text']
                return "I received your question but couldn't generate a proper response. Please try again."
            else:
                error_msg = response.json().get('error', {}).get('message', 'Unknown error')
                return f"**API Error**: {error_msg}\n\nPlease check your API key configuration."
                
        except requests.exceptions.Timeout:
            return "**Request Timeout**: The AI service took too long to respond. Please try again."
        except requests.exceptions.ConnectionError:
            return "**Connection Error**: Could not connect to the AI service. Please check your internet connection."
        except Exception as e:
            # Fallback to rule-based response on error
            return self._fallback_response(question, context)
    
    def _fallback_response(self, question, context):
        """Fallback rule-based response when Gemini is not available"""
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

### Current Status

You currently have **{stats['total_pending']}** pending reports and **{stats['total_in_progress']}** reports in progress. Your current resolution rate stands at **{self._calc_rate(stats['total_resolved'], stats['total_reports'])}%**.

### Urgent Pending Issues
"""
        if urgent:
            for item in urgent[:5]:
                response += f"- Issue ID {item['id']}: {item['title']} in {item['barangay__name']}\n"
        else:
            response += "There are no urgent pending issues at this time, which is excellent news.\n"
        
        response += f"""

### Recommendations for Action

1. Prioritize the {len(urgent)} urgent cases listed above to improve response times
2. Focus resources on barangays with the highest pending counts
3. Review department workload distribution to balance capacity
4. Consider scheduling follow-ups for reports approaching their due dates
"""
        return response
    
    def _generate_accomplishment(self, context):
        """Generate accomplishment report"""
        stats = context['stats']
        by_dept = context['dept_performance']
        
        response = f"""## Municipal Accomplishment Report

**Report Period:** Last 30 Days | **Generated:** {timezone.now().strftime('%B %d, %Y')}

### Executive Summary

The Municipality of Dumingag has demonstrated strong performance in processing citizen reports and addressing municipal concerns. Over the past 30 days, we have successfully processed **{stats['reports_last_30_days']}** new citizen reports, with a total of **{stats['total_resolved']}** cases resolved across all time periods.

### Overall Performance Metrics

The following metrics provide a comprehensive overview of our current operational status:

- Total Reports Received: {stats['total_reports']}
- Reports Resolved: {stats['total_resolved']}
- Reports In Progress: {stats['total_in_progress']}
- Reports Pending: {stats['total_pending']}
- Overall Resolution Rate: {self._calc_rate(stats['total_resolved'], stats['total_reports'])}%

### Department Performance Summary

Our departments continue to work diligently to address citizen concerns:

"""
        for dept in by_dept[:5]:
            rate = self._calc_rate(dept['resolved'], dept['total'])
            dept_name = dept.get('assigned_department__name', 'Department')
            response += f"- **{dept_name}**: {dept['resolved']} of {dept['total']} cases resolved ({rate}% resolution rate)\n"
        
        response += """

### Conclusion

The municipal government of Dumingag continues to demonstrate commitment to efficient citizen service delivery. Our focused approach to timely resolution and transparent communication remains instrumental in building public trust and improving overall citizen satisfaction with municipal services.
"""
        return response
    
    def _department_analysis(self, context):
        """Analyze department performance"""
        by_dept = context['dept_performance']
        
        response = "## Department Performance Analysis\n\n"
        
        for dept in by_dept:
            rate = self._calc_rate(dept['resolved'], dept['total'])
            if rate >= 80:
                status = "Excellent"
                assessment = "Demonstrating strong performance and effectively managing assigned cases."
            elif rate >= 60:
                status = "Good"
                assessment = "Meeting expectations with room for continued improvement."
            else:
                status = "Needs Improvement"
                assessment = "Requires additional support or resources to improve resolution rates."
            
            response += f"""### {dept['assigned_department__name']}

**Performance Metrics**
- Total Cases Assigned: {dept['total']}
- Cases Resolved: {dept['resolved']}
- Cases Pending: {dept['pending']}
- Resolution Rate: {rate}%

**Performance Status: {status}**

{assessment}

"""
        return response
    
    def _barangay_analysis(self, context):
        """Analyze issues by barangay"""
        by_barangay = context['by_barangay']
        
        response = "## Barangay Issue Analysis\n\n"
        response += "### Report Distribution by Barangay\n\n"
        
        response += "The following barangays have submitted the most citizen reports:\n\n"
        
        for i, brgy in enumerate(by_barangay, 1):
            response += f"{i}. **{brgy['barangay__name']}** - {brgy['count']} reports submitted\n"
        
        response += """

### Strategic Insights

Barangays with higher report counts require prioritized resource allocation and attention. Focus your efforts on these areas to address systemic issues and improve citizen satisfaction. Consider conducting detailed needs assessments in these barangays to identify root causes and implement targeted solutions.
"""
        return response
    
    def _general_summary(self, context):
        """General municipal summary"""
        stats = context['stats']
        
        return f"""## Municipal Dashboard Summary

### Current Operational Status

The municipality's current operational snapshot provides a comprehensive view of our service delivery performance:

**Overall Statistics**
- Total Reports Received: {stats['total_reports']} 
- Reports Successfully Resolved: {stats['total_resolved']} ({self._calc_rate(stats['total_resolved'], stats['total_reports'])}% resolution rate)
- Reports Currently In Progress: {stats['total_in_progress']}
- Reports Awaiting Action: {stats['total_pending']}

**Recent Activity Trends**
- New Reports (Past 7 Days): {stats['reports_last_7_days']}
- New Reports (Past 30 Days): {stats['reports_last_30_days']}

### How Can I Assist You?

I can help you with various municipal operations and analyses. Feel free to ask about:

- Detailed analysis of unresolved complaints and urgent pending issues
- Generation of comprehensive accomplishment reports for administrative reviews
- Assessment of individual department performance and resolution rates
- Breakdown of issue distribution across different barangays
- Strategic insights and recommendations for operational improvement
"""
    
    def _calc_rate(self, part, total):
        """Calculate percentage rate"""
        if total == 0:
            return 0
        return round((part / total) * 100, 1)
