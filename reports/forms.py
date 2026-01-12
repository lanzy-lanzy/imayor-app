from django import forms
from .models import Report, ReportComment, IssueType


class ReportForm(forms.ModelForm):
    """Form for citizens to submit reports"""
    
    issue_type = forms.ModelChoiceField(
        queryset=IssueType.objects.all(),
        empty_label="Select Issue Type",
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
            'x-model': 'issueType'
        })
    )
    
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Brief title of the issue'
        })
    )
    
    description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
            'rows': 4,
            'placeholder': 'Describe the issue in detail...'
        })
    )
    
    photo = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'hidden',
            'accept': 'image/*',
            'x-ref': 'photoInput',
            '@change': 'previewPhoto($event)'
        })
    )
    
    latitude = forms.FloatField(
        required=False,
        widget=forms.HiddenInput(attrs={'x-model': 'latitude'})
    )
    
    longitude = forms.FloatField(
        required=False,
        widget=forms.HiddenInput(attrs={'x-model': 'longitude'})
    )
    
    address_details = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Street, landmark, or additional location details'
        })
    )
    
    class Meta:
        model = Report
        fields = ['issue_type', 'title', 'description', 'photo', 'latitude', 'longitude', 'address_details']


class ReportStatusForm(forms.ModelForm):
    """Form for department to update report status"""
    
    class Meta:
        model = Report
        fields = ['status', 'priority', 'resolution_notes']
        widgets = {
            'status': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
            }),
            'priority': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500'
            }),
            'resolution_notes': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
                'rows': 3,
                'placeholder': 'Add resolution notes...'
            }),
        }


class ReportCommentForm(forms.ModelForm):
    """Form for adding comments to reports"""
    
    class Meta:
        model = ReportComment
        fields = ['content', 'is_internal']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500',
                'rows': 2,
                'placeholder': 'Add a comment...'
            }),
            'is_internal': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 text-blue-600 rounded focus:ring-blue-500'
            }),
        }
