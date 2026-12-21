from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from accounts.mixins import role_required
from accounts.models import User
from .forms import CompanyForm
from .models import Company


@role_required(User.Role.RECRUITER)
def company_register_view(request):
    company = getattr(request.user, 'company', None)
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES, instance=company)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.owner = request.user
            obj.save()
            messages.success(request, "Company profile saved! Awaiting placement admin approval.")
            return redirect('recruiter_dashboard')
    else:
        form = CompanyForm(instance=company)
    return render(request, 'companies/company_form.html', {'form': form, 'company': company})


@role_required(User.Role.ADMIN)
def pending_companies_view(request):
    companies = Company.objects.select_related('owner').all()
    return render(request, 'companies/pending_companies.html', {'companies': companies})


@role_required(User.Role.ADMIN)
@require_POST
def toggle_company_approval_view(request, pk):
    company = get_object_or_404(Company, pk=pk)
    action = request.POST.get('action')
    if action == 'approve':
        company.is_approved = True
        company.save()
        messages.success(request, f"{company.name} approved.")
    elif action == 'reject':
        company.is_approved = False
        company.save()
        messages.warning(request, f"{company.name} marked as unapproved.")
    return redirect('pending_companies')
