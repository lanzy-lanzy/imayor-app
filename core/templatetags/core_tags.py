from django import template
from core.models import User

register = template.Library()


@register.filter
def is_citizen(user):
    return user.is_authenticated and user.role == User.Role.CITIZEN


@register.filter
def is_department(user):
    return user.is_authenticated and user.role == User.Role.DEPARTMENT


@register.filter
def is_mayor(user):
    return user.is_authenticated and user.role == User.Role.MAYOR


@register.simple_tag
def role_badge_class(role):
    """Return Tailwind classes for role badge"""
    classes = {
        'CITIZEN': 'bg-green-100 text-green-800',
        'DEPARTMENT': 'bg-blue-100 text-blue-800',
        'MAYOR': 'bg-purple-100 text-purple-800',
        'ADMIN': 'bg-red-100 text-red-800',
    }
    return classes.get(role, 'bg-gray-100 text-gray-800')


@register.simple_tag
def status_badge_class(status):
    """Return Tailwind classes for status badge"""
    classes = {
        'PENDING': 'bg-yellow-100 text-yellow-800',
        'IN_PROGRESS': 'bg-blue-100 text-blue-800',
        'RESOLVED': 'bg-green-100 text-green-800',
        'REJECTED': 'bg-red-100 text-red-800',
    }
    return classes.get(status, 'bg-gray-100 text-gray-800')
