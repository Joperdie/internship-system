from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from internships.models import InternshipRequest

from .forms import RegistrationForm
from .models import CustomUser


def register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        # Self-registration only ever creates students; staff assign other roles in /admin/.
        user.groups.add(Group.objects.get_or_create(name='Student')[0])
        messages.success(request, "Account created. You can now log in.")
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def dashboard(request):
    role = request.user.role
    context = {'role': role}
    requests = InternshipRequest.objects.select_related('student__user')
    if role == 'Student':
        context['requests'] = requests.filter(student__user=request.user)
    elif role == 'Lecturer':
        context['requests'] = requests.filter(status='PENDING')
    elif role == 'Admin':
        context['user_count'] = CustomUser.objects.count()
    return render(request, 'accounts/dashboard.html', context)


@login_required
def lecturer_dashboard(request):
    # Check if user belongs to 'Lecturer' group or is superuser
    if not (request.user.groups.filter(name='Lecturer').exists() or request.user.is_superuser):
        raise PermissionDenied  # Triggers 403 Forbidden Response
    requests = InternshipRequest.objects.select_related('student__user').filter(status='PENDING')
    return render(request, 'accounts/lecturer_dashboard.html', {'requests': requests})


@login_required
def profile(request):
    return render(request, 'accounts/profile.html')
