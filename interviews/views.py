from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404

from accounts.mixins import role_required
from accounts.models import User
from applications.models import Application
from .forms import InterviewForm
from .models import Interview


@login_required
def interview_calendar_view(request):
    return render(request, 'interviews/calendar.html')


@login_required
def interview_events_json(request):
    user = request.user
    if user.is_student:
        qs = Interview.objects.filter(application__student__user=user)
    elif user.is_recruiter:
        qs = Interview.objects.filter(application__job__company__owner=user)
    else:
        qs = Interview.objects.all()

    qs = qs.select_related('application__student', 'application__job__company')
    events = []
    for iv in qs:
        color = '#4F46E5' if iv.mode == Interview.Mode.ONLINE else '#10B981'
        events.append({
            'id': iv.id,
            'title': f"{iv.application.student.full_name} — {iv.application.job.title}",
            'start': iv.scheduled_at.isoformat(),
            'end': iv.end_time.isoformat(),
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'company': iv.application.job.company.name,
                'job': iv.application.job.title,
                'student': iv.application.student.full_name,
                'mode': iv.get_mode_display(),
                'venue': iv.link_or_venue,
                'notes': iv.notes,
                'ics_url': f"/interviews/{iv.id}/ics/",
            },
        })
    return JsonResponse(events, safe=False)


@role_required(User.Role.RECRUITER)
def schedule_interview_view(request, app_id):
    app = get_object_or_404(
        Application.objects.select_related('job__company', 'student'),
        pk=app_id,
    )
    if app.job.company.owner != request.user:
        raise PermissionDenied("Unauthorized.")

    if request.method == 'POST':
        form = InterviewForm(request.POST)
        if form.is_valid():
            iv = form.save(commit=False)
            iv.application = app
            iv.created_by = request.user
            start = iv.scheduled_at
            end = start + timedelta(minutes=iv.duration_minutes)

            # Student conflict check (blocking)
            student_interviews = Interview.objects.filter(application__student=app.student)
            conflict = any(
                start < existing.end_time and end > existing.scheduled_at
                for existing in student_interviews
            )
            if conflict:
                messages.error(request, "Conflict: This student already has another interview during that time slot.")
                return render(request, 'interviews/schedule_form.html', {'form': form, 'app': app})

            # Recruiter overlap check (warning)
            recruiter_interviews = Interview.objects.filter(created_by=request.user)
            rec_overlap = any(
                start < existing.end_time and end > existing.scheduled_at
                for existing in recruiter_interviews
            )
            if rec_overlap:
                messages.warning(request, "Note: You have another interview overlapping this slot.")

            iv.save()
            if app.status in [Application.Status.APPLIED, Application.Status.SHORTLISTED]:
                app.status = Application.Status.INTERVIEW
                app._changed_by = request.user
                app.save()
            messages.success(request, f"Interview scheduled with {app.student.full_name}!")
            return redirect('job_applicants', pk=app.job.pk)
    else:
        form = InterviewForm()

    return render(request, 'interviews/schedule_form.html', {'form': form, 'app': app})


@login_required
def download_interview_ics(request, pk):
    iv = get_object_or_404(
        Interview.objects.select_related('application__job__company', 'application__student'),
        pk=pk,
    )
    dt_start = iv.scheduled_at.strftime('%Y%m%dT%H%M%S')
    dt_end = iv.end_time.strftime('%Y%m%dT%H%M%S')
    ics_content = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//Smart Placement Portal//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:interview-{iv.id}@placementportal\r\n"
        f"DTSTART:{dt_start}\r\n"
        f"DTEND:{dt_end}\r\n"
        f"SUMMARY:Interview - {iv.application.job.title} ({iv.application.job.company.name})\r\n"
        f"LOCATION:{iv.link_or_venue}\r\n"
        f"DESCRIPTION:{iv.notes}\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )
    response = HttpResponse(ics_content, content_type='text/calendar')
    response['Content-Disposition'] = f'attachment; filename="interview_{iv.id}.ics"'
    return response
