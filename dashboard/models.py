"""
Dashboard app - Analytics and AI-powered insights for iMayor
"""
from django.db import models
from django.conf import settings


class AIConversation(models.Model):
    """Store AI conversation history for the mayor"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    question = models.TextField()
    answer = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"AI Chat: {self.question[:50]}..."


class AccomplishmentReport(models.Model):
    """Generated accomplishment reports"""
    title = models.CharField(max_length=200)
    content = models.TextField()
    period_start = models.DateField()
    period_end = models.DateField()
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
