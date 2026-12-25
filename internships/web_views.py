"""HTML pages for students and lecturers."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import InternshipRequestForm
from .models import InternshipRequest


@login_required
def create_request(request):
    if request.user.role != 'Student':
        raise PermissionDenied
    form = InternshipRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.instance.student = request.user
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
