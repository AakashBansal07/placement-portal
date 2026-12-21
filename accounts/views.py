from io import BytesIO
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import get_template
from xhtml2pdf import pisa

from .forms import RegisterForm, StudentProfileForm
from .mixins import role_required
from .models import User, StudentProfile, Skill


class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome aboard, {user.username}!")
            if user.is_recruiter:
                return redirect('company_register')
            return redirect('dashboard_redirect')
    else:
        initial_role = request.GET.get('role', User.Role.STUDENT)
        if initial_role not in [User.Role.STUDENT, User.Role.RECRUITER]:
            initial_role = User.Role.STUDENT
        form = RegisterForm(initial={'role': initial_role})
    return render(request, 'accounts/register.html', {'form': form})


@role_required(User.Role.STUDENT)
def profile_edit_view(request):
    profile, _ = StudentProfile.objects.get_or_create(
        user=request.user,
        defaults={'full_name': request.user.username, 'roll_number': f"ROLL-{request.user.id}"},
    )
    if request.method == 'POST':
        form = StudentProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('profile_edit')
    else:
        form = StudentProfileForm(instance=profile)
    all_skills = list(Skill.objects.values_list('name', flat=True))
    return render(request, 'accounts/profile_edit.html', {
        'form': form,
        'profile': profile,
        'all_skills': all_skills,
    })


@role_required(User.Role.STUDENT)
def resume_preview_view(request):
    profile = get_object_or_404(StudentProfile, user=request.user)
    template_style = request.GET.get('style', 'modern')
    if template_style not in ['modern', 'classic']:
        template_style = 'modern'
    return render(request, 'accounts/resume_preview.html', {
        'profile': profile,
        'style': template_style,
    })


@role_required(User.Role.STUDENT)
def resume_download_view(request):
    profile = get_object_or_404(StudentProfile, user=request.user)
    template_style = request.GET.get('style', 'modern')
    template_name = 'accounts/resume_pdf_classic.html' if template_style == 'classic' else 'accounts/resume_pdf_modern.html'
    template = get_template(template_name)
    html = template.render({'profile': profile})
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)
    if not pdf.err:
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        filename = f"{profile.roll_number}_Resume_{template_style}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    messages.error(request, "Could not generate PDF. Please check your profile details.")
    return redirect('resume_preview')
