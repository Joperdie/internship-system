"""HTML pages for students and lecturers."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import InternshipRequestForm, StudentProfileForm
from .models import InternshipRequest, StudentProfile


@login_required
def edit_profile(request):
    if request.user.role != 'Student':
        raise PermissionDenied
    profile = StudentProfile.objects.filter(user=request.user).first() or StudentProfile(
        user=request.user, student_id=request.user.student_id or '')
    form = StudentProfileForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Student profile saved.")
        return redirect('request-create')
    return render(request, 'internships/profile_form.html', {'form': form})


@login_required
def create_request(request):
    if request.user.role != 'Student':
        raise PermissionDenied
    profile = StudentProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.info(request, "Complete your student profile before requesting an internship.")
        return redirect('student-profile')
    form = InternshipRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.instance.student = profile
        form.save()
        messages.success(request, "Internship request submitted.")
        return redirect('dashboard')
    return render(request, 'internships/request_form.html', {'form': form})


@login_required
@require_POST
def decide_request(request, pk):
    if request.user.role not in ('Lecturer', 'Admin'):
        raise PermissionDenied
    decision = request.POST.get('decision')
    if decision not in ('APPROVED', 'REJECTED'):
        raise PermissionDenied
    item = get_object_or_404(InternshipRequest, pk=pk, status='PENDING')
    item.status = decision
    item.save(update_fields=['status'])
    messages.success(request, f"{item.company_name}: {item.get_status_display()}.")
    return redirect('dashboard')
