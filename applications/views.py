import csv
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from accounts.mixins import role_required
from accounts.models import User, StudentProfile
from jobs.models import Job
from .models import Application


@role_required(User.Role.STUDENT)
def my_applications_view(request):
    student = get_object_or_404(StudentProfile, user=request.user)
    status_filter = request.GET.get('status', '').strip()
    qs = Application.objects.filter(student=student).select_related(
        'job', 'job__company'
    ).prefetch_related('status_logs', 'interviews')
    if status_filter:
        qs = qs.filter(status=status_filter)
    return render(request, 'applications/my_applications.html', {
        'applications': qs,
        'status_filter': status_filter,
        'status_choices': Application.Status.choices,
    })


@role_required(User.Role.STUDENT)
@require_POST
def apply_job_view(request, job_id):
    student = get_object_or_404(StudentProfile, user=request.user)
    job = get_object_or_404(Job, pk=job_id)

    if student.completeness < 80:
        messages.error(request, f"Your profile is {student.completeness}% complete. Reach at least 80% before applying.")
        return redirect('profile_edit')

    eligible, reasons = job.check_eligibility(student)
    if not eligible:
        messages.error(request, "You are not eligible for this job: " + " ".join(reasons))
        return redirect('job_detail', pk=job.pk)

    if Application.objects.filter(student=student, job=job).exists():
        messages.warning(request, "You have already applied for this job.")
        return redirect('job_detail', pk=job.pk)

    cover_note = request.POST.get('cover_note', '').strip()
    Application.objects.create(
        student=student,
        job=job,
        cover_note=cover_note,
    )
    messages.success(request, f"Successfully applied to {job.title} at {job.company.name}!")
    return redirect('my_applications')


@role_required(User.Role.STUDENT)
@require_POST
def withdraw_application_view(request, pk):
    student = get_object_or_404(StudentProfile, user=request.user)
    app = get_object_or_404(Application, pk=pk, student=student)
    if app.status != Application.Status.APPLIED:
        messages.error(request, "You can only withdraw applications that are still in 'Applied' status.")
        return redirect('my_applications')
    job_title = app.job.title
    app.delete()
    messages.info(request, f"Withdrew your application for {job_title}.")
    return redirect('my_applications')


@role_required(User.Role.RECRUITER)
def job_applicants_view(request, pk):
    job = get_object_or_404(Job.objects.select_related('company'), pk=pk)
    if job.company.owner != request.user:
        raise PermissionDenied("You do not own this job posting.")
    applicants = Application.objects.filter(job=job).select_related(
        'student', 'student__user'
    ).prefetch_related('student__skills')
    return render(request, 'applications/job_applicants.html', {
        'job': job,
        'applicants': applicants,
    })


@role_required(User.Role.RECRUITER)
@require_POST
def update_application_status_view(request, pk):
    app = get_object_or_404(Application.objects.select_related('job__company', 'student'), pk=pk)
    if app.job.company.owner != request.user:
        raise PermissionDenied("Unauthorized.")

    new_status = request.POST.get('status', '').strip()
    remarks = request.POST.get('remarks', None)

    if remarks is not None:
        app.remarks = remarks.strip()

    if new_status and new_status != app.status:
        if not app.can_transition_to(new_status):
            messages.error(request, f"Invalid transition from {app.status} to {new_status}.")
        else:
            app.status = new_status
            app._changed_by = request.user
            app.save()
            messages.success(request, f"Updated {app.student.full_name} to {app.get_status_display()}.")
    elif remarks is not None:
        app.save(update_fields=['remarks', 'updated_at'])
        messages.success(request, "Remarks saved.")

    if request.headers.get('HX-Request'):
        return render(request, 'applications/partials/applicant_row.html', {'app': app})
    return redirect('job_applicants', pk=app.job.pk)


@role_required(User.Role.RECRUITER)
def export_applicants_csv(request, pk):
    job = get_object_or_404(Job.objects.select_related('company'), pk=pk)
    if job.company.owner != request.user:
        raise PermissionDenied("Unauthorized.")

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="applicants_{job.pk}.csv"'
    writer = csv.writer(response)
    writer.writerow(['Full Name', 'Roll Number', 'Branch', 'CGPA', 'Backlogs', 'Match Score (%)', 'Status', 'Email', 'Remarks'])

    applicants = Application.objects.filter(job=job).select_related('student', 'student__user')
    for app in applicants:
        writer.writerow([
            app.student.full_name,
            app.student.roll_number,
            app.student.branch,
            app.student.cgpa,
            app.student.backlogs,
            app.match_score,
            app.get_status_display(),
            app.student.user.email,
            app.remarks,
        ])
    return response
