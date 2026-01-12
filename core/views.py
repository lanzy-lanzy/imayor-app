from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.http import HttpResponse
from .forms import CitizenRegistrationForm, CustomLoginForm, UserProfileForm
from .models import User, ActivityLog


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
