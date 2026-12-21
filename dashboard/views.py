import csv
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Q
from django.db.models.functions import TruncDate
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.mixins import role_required
from accounts.models import User, StudentProfile
from applications.models import Application
from applications.utils import compute_match_score
from companies.models import Company
from interviews.models import Interview
from jobs.models import Job


def landing_view(request):
    stats = {
        'students_placed': StudentProfile.objects.filter(is_placed=True).count(),
        'companies_count': Company.objects.filter(is_approved=True).count(),
        'active_jobs': Job.objects.active().count(),
    }
    featured_jobs = Job.objects.active().select_related('company')[:3]
    return render(request, 'landing.html', {'stats': stats, 'featured_jobs': featured_jobs})


@login_required
def dashboard_redirect_view(request):
    user = request.user
    if user.is_placement_admin:
        return redirect('admin_dashboard')
    elif user.is_recruiter:
        return redirect('recruiter_dashboard')
    return redirect('student_dashboard')


@role_required(User.Role.STUDENT)
def student_dashboard_view(request):
    student, _ = StudentProfile.objects.get_or_create(
        user=request.user,
        defaults={'full_name': request.user.username, 'roll_number': f"ROLL-{request.user.id}"},
    )
    eligible_jobs = list(Job.objects.eligible_for(student).select_related('company').prefetch_related('required_skills'))
    recommended = sorted(
        [(j, compute_match_score(student, j)) for j in eligible_jobs],
        key=lambda x: x[1],
        reverse=True,
    )[:4]

    applications = Application.objects.filter(student=student).select_related('job', 'job__company')
    upcoming_interviews = Interview.objects.filter(
        application__student=student,
        scheduled_at__gte=timezone.now(),
    ).select_related('application__job__company')[:4]

    stats = {
        'total_applied': applications.count(),
        'shortlisted': applications.filter(status=Application.Status.SHORTLISTED).count(),
        'interviews': applications.filter(status=Application.Status.INTERVIEW).count(),
        'selected': applications.filter(status=Application.Status.SELECTED).count(),
    }
    return render(request, 'dashboard/student_dashboard.html', {
        'student': student,
        'recommended': recommended,
        'recent_applications': applications[:5],
        'upcoming_interviews': upcoming_interviews,
        'stats': stats,
    })


@role_required(User.Role.RECRUITER)
def recruiter_dashboard_view(request):
    company = getattr(request.user, 'company', None)
    jobs = Job.objects.filter(company=company) if company else Job.objects.none()
    apps = Application.objects.filter(job__company=company) if company else Application.objects.none()
    total_apps = apps.count()
    selected_count = apps.filter(status=Application.Status.SELECTED).count()
    selection_rate = round((selected_count / total_apps) * 100, 1) if total_apps else 0

    upcoming_interviews = Interview.objects.filter(
        application__job__company=company,
        scheduled_at__gte=timezone.now(),
    ).select_related('application__student', 'application__job')[:5] if company else []

    return render(request, 'dashboard/recruiter_dashboard.html', {
        'company': company,
        'jobs': jobs,
        'stats': {
            'total_jobs': jobs.count(),
            'active_jobs': jobs.filter(status=Job.Status.OPEN).count(),
            'total_applicants': total_apps,
            'selection_rate': selection_rate,
        },
        'upcoming_interviews': upcoming_interviews,
    })


@role_required(User.Role.ADMIN)
def admin_dashboard_view(request):
    total_students = StudentProfile.objects.count()
    placed_students = StudentProfile.objects.filter(is_placed=True).count()
    placement_pct = round((placed_students / total_students) * 100, 1) if total_students else 0

    avg_pkg = Application.objects.filter(
        status=Application.Status.SELECTED,
        job__job_type=Job.JobType.FULL_TIME,
    ).aggregate(avg=Avg('job__salary_max'))['avg'] or 0

    stats = {
        'total_students': total_students,
        'placed_students': placed_students,
        'placement_pct': placement_pct,
        'active_jobs': Job.objects.active().count(),
        'companies': Company.objects.filter(is_approved=True).count(),
        'pending_companies': Company.objects.filter(is_approved=False).count(),
        'avg_package': round(float(avg_pkg), 2),
    }
    users_list = User.objects.all().order_by('-date_joined')[:25]
    return render(request, 'dashboard/admin_dashboard.html', {
        'stats': stats,
        'users_list': users_list,
    })


@role_required(User.Role.ADMIN)
@require_POST
def toggle_user_active_view(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        messages.error(request, "You cannot deactivate your own account.")
    else:
        target.is_active = not target.is_active
        target.save(update_fields=['is_active'])
        messages.success(request, f"User {target.username} {'activated' if target.is_active else 'deactivated'}.")
    return redirect('admin_dashboard')


@role_required(User.Role.ADMIN)
def chart_data_api(request, chart_name):
    days = int(request.GET.get('days', 30))
    since = timezone.now() - timedelta(days=days)

    if chart_name == 'placements-by-branch':
        data = (
            StudentProfile.objects.values('branch')
            .annotate(placed=Count('id', filter=Q(is_placed=True)), total=Count('id'))
            .order_by('branch')
        )
        return JsonResponse({
            'labels': [d['branch'] for d in data],
            'datasets': [
                {'label': 'Placed', 'data': [d['placed'] for d in data], 'backgroundColor': '#4F46E5'},
                {'label': 'Total', 'data': [d['total'] for d in data], 'backgroundColor': '#CBD5E1'},
            ],
        })

    elif chart_name == 'company-hires':
        data = (
            Company.objects.annotate(
                hires=Count('jobs__applications', filter=Q(jobs__applications__status=Application.Status.SELECTED))
            )
            .filter(hires__gt=0)
            .order_by('-hires')[:10]
        )
        return JsonResponse({
            'labels': [c.name for c in data],
            'datasets': [
                {'label': 'Selected Hires', 'data': [c.hires for c in data], 'backgroundColor': '#10B981'},
            ],
        })

    elif chart_name == 'applications-by-status':
        data = Application.objects.values('status').annotate(count=Count('id'))
        return JsonResponse({
            'labels': [d['status'] for d in data],
            'datasets': [{
                'data': [d['count'] for d in data],
                'backgroundColor': ['#6366F1', '#F59E0B', '#3B82F6', '#10B981', '#F43F5E'],
            }],
        })

    elif chart_name == 'applications-over-time':
        data = (
            Application.objects.filter(applied_at__gte=since)
            .annotate(day=TruncDate('applied_at'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )
        return JsonResponse({
            'labels': [d['day'].strftime('%b %d') for d in data],
            'datasets': [{
                'label': 'Applications',
                'data': [d['count'] for d in data],
                'borderColor': '#4F46E5',
                'backgroundColor': 'rgba(79, 70, 229, 0.15)',
                'fill': True,
                'tension': 0.3,
            }],
        })

    elif chart_name == 'avg-package-by-branch':
        data = (
            Application.objects.filter(
                status=Application.Status.SELECTED,
                job__job_type=Job.JobType.FULL_TIME,
            )
            .values('student__branch')
            .annotate(avg_pkg=Avg('job__salary_max'))
            .order_by('student__branch')
        )
        return JsonResponse({
            'labels': [d['student__branch'] for d in data],
            'datasets': [{
                'label': 'Avg Package (LPA)',
                'data': [round(float(d['avg_pkg'] or 0), 2) for d in data],
                'backgroundColor': '#8B5CF6',
            }],
        })

    elif chart_name == 'job-type-split':
        data = Job.objects.values('job_type').annotate(count=Count('id'))
        return JsonResponse({
            'labels': [d['job_type'] for d in data],
            'datasets': [{
                'data': [d['count'] for d in data],
                'backgroundColor': ['#4F46E5', '#10B981'],
            }],
        })

    return JsonResponse({'error': 'Unknown chart'}, status=404)


@role_required(User.Role.ADMIN)
def export_placement_report_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="placement_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Roll Number', 'Full Name', 'Branch', 'Grad Year', 'CGPA', 'Placed', 'Applications Count'])
    for s in StudentProfile.objects.annotate(app_count=Count('applications')):
        writer.writerow([
            s.roll_number, s.full_name, s.branch, s.graduation_year, s.cgpa,
            'Yes' if s.is_placed else 'No', s.app_count
        ])
    return response


def error_403(request, exception=None):
    return render(request, 'errors/403.html', status=403)


def error_404(request, exception=None):
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    return render(request, 'errors/500.html', status=500)
