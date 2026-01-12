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
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CITIZEN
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
