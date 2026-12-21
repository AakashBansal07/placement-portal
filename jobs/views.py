from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from accounts.mixins import role_required
from accounts.models import User, Skill
from applications.models import Application
from applications.utils import compute_match_score
from .forms import JobForm
from .models import Job


@login_required
def job_list_view(request):
    qs = Job.objects.select_related('company').prefetch_related('required_skills').filter(
        company__is_approved=True
    )

    show_all = request.GET.get('show_all') == '1'
    q = request.GET.get('q', '').strip()
    job_type = request.GET.get('job_type', '').strip()
    location = request.GET.get('location', '').strip()
    remote = request.GET.get('remote', '')
    min_salary = request.GET.get('min_salary', '').strip()
    skill_filter = request.GET.get('skill', '').strip().lower()
    sort_by = request.GET.get('sort', 'newest')

    student = getattr(request.user, 'student_profile', None) if request.user.is_student else None

    if student and not show_all:
        qs = Job.objects.eligible_for(student).select_related('company').prefetch_related('required_skills')

    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(company__name__icontains=q)
            | Q(required_skills__name__icontains=q)
        ).distinct()
    if job_type:
        qs = qs.filter(job_type=job_type)
    if location:
        qs = qs.filter(location__icontains=location)
    if remote == '1':
        qs = qs.filter(is_remote=True)
    if min_salary:
        try:
            qs = qs.filter(salary_max__gte=float(min_salary))
        except ValueError:
            pass
    if skill_filter:
        qs = qs.filter(required_skills__name=skill_filter)

    jobs_list = list(qs)
    applied_job_ids = set()
    if student:
        applied_job_ids = set(
            Application.objects.filter(student=student).values_list('job_id', flat=True)
        )

    enriched = []
    for job in jobs_list:
        score = compute_match_score(student, job) if student else None
        eligible, reasons = job.check_eligibility(student) if student else (True, [])
        enriched.append({
            'job': job,
            'match_score': score,
            'is_eligible': eligible,
            'ineligible_reasons': reasons,
            'has_applied': job.id in applied_job_ids,
        })

    if sort_by == 'deadline':
        enriched.sort(key=lambda x: x['job'].deadline)
    elif sort_by == 'salary':
        enriched.sort(key=lambda x: x['job'].salary_max, reverse=True)
    elif sort_by == 'match' and student:
        enriched.sort(key=lambda x: x['match_score'] or 0, reverse=True)
    else:
        enriched.sort(key=lambda x: x['job'].created_at, reverse=True)

    paginator = Paginator(enriched, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'skills': Skill.objects.all()[:40],
        'filters': {
            'q': q,
            'job_type': job_type,
            'location': location,
            'remote': remote,
            'min_salary': min_salary,
            'skill': skill_filter,
            'sort': sort_by,
            'show_all': show_all,
        },
    }
    if request.GET.get('partial') == '1' or request.headers.get('HX-Request'):
        return render(request, 'jobs/partials/job_list_results.html', context)
    return render(request, 'jobs/job_list.html', context)


@login_required
def job_detail_view(request, pk):
    job = get_object_or_404(
        Job.objects.select_related('company').prefetch_related('required_skills'),
        pk=pk,
    )
    student = getattr(request.user, 'student_profile', None) if request.user.is_student else None
    match_score = None
    matched_skills = []
    missing_skills = []
    is_eligible = True
    ineligible_reasons = []
    existing_application = None

    req_skills = list(job.required_skills.all())
    if student:
        match_score = compute_match_score(student, job)
        is_eligible, ineligible_reasons = job.check_eligibility(student)
        student_skill_ids = set(student.skills.values_list('id', flat=True))
        for sk in req_skills:
            if sk.id in student_skill_ids:
                matched_skills.append(sk)
            else:
                missing_skills.append(sk)
        existing_application = Application.objects.filter(student=student, job=job).first()
    else:
        missing_skills = req_skills

    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'student': student,
        'match_score': match_score,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'is_eligible': is_eligible,
        'ineligible_reasons': ineligible_reasons,
        'existing_application': existing_application,
    })


@role_required(User.Role.RECRUITER)
def job_create_view(request):
    company = getattr(request.user, 'company', None)
    if not company:
        messages.warning(request, "Please register your company profile first.")
        return redirect('company_register')
    if not company.is_approved:
        messages.warning(request, "Your company is awaiting placement admin approval before posting jobs.")
        return redirect('recruiter_dashboard')

    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.company = company
            job.save()
            form.save_m2m()
            # Re-save skills via custom save
            raw = form.cleaned_data.get('skills_text', '')
            names = {s.strip().lower() for s in raw.split(',') if s.strip()}
            job.required_skills.set([Skill.objects.get_or_create(name=n)[0] for n in names])
            messages.success(request, f"Job '{job.title}' posted successfully!")
            return redirect('job_detail', pk=job.pk)
    else:
        form = JobForm()
    return render(request, 'jobs/job_form.html', {'form': form, 'is_edit': False})


@role_required(User.Role.RECRUITER)
def job_edit_view(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.company.owner != request.user:
        raise PermissionDenied("You can only edit your own company's jobs.")
    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Job updated successfully.")
            return redirect('job_detail', pk=job.pk)
    else:
        form = JobForm(instance=job)
    return render(request, 'jobs/job_form.html', {'form': form, 'job': job, 'is_edit': True})


@role_required(User.Role.RECRUITER)
@require_POST
def job_toggle_status_view(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if job.company.owner != request.user:
        raise PermissionDenied("You can only manage your own company's jobs.")
    job.status = Job.Status.CLOSED if job.status == Job.Status.OPEN else Job.Status.OPEN
    job.save(update_fields=['status'])
    messages.info(request, f"Job status changed to {job.get_status_display()}.")
    return redirect('job_detail', pk=job.pk)
