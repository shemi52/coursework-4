from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Sum, Q
from django.urls import reverse

from .models import (
    User, Category, Skill, Company,
    Vacancy, VacancySkill, Application,
)
from .forms import VacancyForm, ApplicationForm, CompanyForm


def vacancy_list(request):
    qs = Vacancy.objects.active_vacancies().with_company_info()

    category_slug = request.GET.get('category')
    if category_slug:
        qs = qs.filter(category__slug=category_slug)

    employment = request.GET.get('employment')
    if employment:
        qs = qs.filter(employment_type=employment)

    city = request.GET.get('city')
    if city:
        qs = qs.filter(company__city__icontains=city)

    show_salary_only = request.GET.get('salary_only')
    if show_salary_only:
        qs = qs.exclude(salary_from__isnull=True).exclude(salary_from=0)

    qs = qs.annotate(applications_count=Count('applications'))

    order = request.GET.get('order', '-created_at')
    allowed_orders = ['-created_at', 'created_at', '-salary_from', 'salary_from', '-views_count']
    if order not in allowed_orders:
        order = '-created_at'
    qs = qs.order_by(order)

    categories = Category.objects.all()

    return render(request, 'recruitment/vacancy_list.html', {
        'vacancies': qs,
        'categories': categories,
    })


def vacancy_detail(request, pk):
    vacancy = get_object_or_404(
        Vacancy.objects.select_related('company', 'category'),
        pk=pk,
    )
    vacancy_with_skills = Vacancy.objects.prefetch_related(
        'vacancy_skills__skill'
    ).get(pk=pk)

    vacancy.increment_views()

    return render(request, 'recruitment/vacancy_detail.html', {
        'vacancy': vacancy_with_skills,
    })


def company_list(request):
    companies = Company.objects.annotate(
        active_vacancy_count=Count('vacancies', filter=Q(vacancies__is_active=True)),
        avg_salary=Avg('vacancies__salary_from'),
        total_views=Sum('vacancies__views_count'),
    ).select_related('owner').order_by('-active_vacancy_count')

    companies = companies.prefetch_related('vacancies')

    return render(request, 'recruitment/company_list.html', {'companies': companies})


def company_detail(request, pk):
    company = get_object_or_404(
        Company.objects.select_related('owner'),
        pk=pk,
    )
    active_vacancies = company.vacancies.filter(is_active=True).order_by('-created_at')

    return render(request, 'recruitment/company_detail.html', {
        'company': company,
        'vacancies': active_vacancies,
    })


@login_required
def company_create(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES)
        if form.is_valid():
            company = form.save(commit=False)
            company.owner = request.user
            company.save()
            return redirect(reverse('recruitment:company_detail', args=[company.pk]))
    else:
        form = CompanyForm()
    return render(request, 'recruitment/form.html', {
        'form': form, 'action': 'Создать компанию',
        'cancel_url': reverse('recruitment:company_list'),
    })


@login_required
def company_edit(request, pk):
    company = get_object_or_404(Company, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES, instance=company)
        if form.is_valid():
            form.save()
            return redirect(reverse('recruitment:company_detail', args=[company.pk]))
    else:
        form = CompanyForm(instance=company)
    return render(request, 'recruitment/form.html', {
        'form': form, 'action': 'Редактировать компанию',
        'cancel_url': reverse('recruitment:company_detail', args=[company.pk]),
    })


@login_required
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk, owner=request.user)
    if request.method == 'POST':
        company.delete()
        return redirect(reverse('recruitment:company_list'))
    return render(request, 'recruitment/form.html', {
        'confirm_delete': True, 'object_name': company.name,
        'action': 'Удалить компанию',
        'cancel_url': reverse('recruitment:company_detail', args=[company.pk]),
    })


@login_required
def apply_to_vacancy(request, vacancy_pk):
    vacancy = get_object_or_404(Vacancy, pk=vacancy_pk)

    already_applied = Application.objects.filter(
        vacancy=vacancy, candidate=request.user
    ).exists()

    if already_applied:
        return redirect(vacancy.get_absolute_url())

    if request.method == 'POST':
        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.vacancy = vacancy
            application.candidate = request.user
            application.save()
            return redirect(reverse('recruitment:application_detail', args=[application.pk]))
    else:
        form = ApplicationForm()

    return render(request, 'recruitment/form.html', {
        'form': form, 'action': f'Отклик на «{vacancy.title}»',
        'cancel_url': reverse('recruitment:vacancy_detail', args=[vacancy.pk]),
    })


@login_required
def application_delete(request, pk):
    application = get_object_or_404(Application, pk=pk, candidate=request.user)
    if request.method == 'POST':
        application.delete()
        return redirect(reverse('recruitment:my_applications'))
    return render(request, 'recruitment/form.html', {
        'confirm_delete': True,
        'object_name': f'отклик на «{application.vacancy.title}»',
        'action': 'Удалить отклик',
        'cancel_url': reverse('recruitment:my_applications'),
    })


@login_required
def my_applications(request):
    applications = (
        request.user.applications
        .select_related('vacancy__company')
        .order_by('-created_at')
    )

    hide_rejected = request.GET.get('hide_rejected')
    if hide_rejected:
        applications = applications.exclude(status='rejected')

    return render(request, 'recruitment/my_applications.html', {
        'applications': applications,
    })


def statistics_view(request):
    vacancies_with_stats = Vacancy.objects.annotate(
        applications_count=Count('applications')
    ).order_by('-applications_count')[:10]

    salary_by_category = Category.objects.annotate(
        avg_salary=Avg('vacancies__salary_from'),
        vacancy_count=Count('vacancies'),
    ).order_by('-avg_salary')

    total_stats = Vacancy.objects.aggregate(
        total_views=Sum('views_count'),
        avg_salary_overall=Avg('salary_from'),
        total_vacancies=Count('id'),
    )

    return render(request, 'recruitment/statistics.html', {
        'vacancies_with_stats': vacancies_with_stats,
        'salary_by_category': salary_by_category,
        'total_stats': total_stats,
    })
