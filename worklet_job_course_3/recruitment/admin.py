from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html
from django.contrib.admin import SimpleListFilter

from .models import (
    User, Category, Skill, Company,
    Vacancy, VacancySkill, Application, CandidateProfile, Review,
)


class VerifiedCompanyFilter(SimpleListFilter):
    title = 'Верифицированная компания'
    parameter_name = 'verified_company'

    def lookups(self, request, model_admin):
        companies = Company.objects.filter(verified=True).order_by('name')
        return [(c.id, c.name) for c in companies]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(company_id=self.value())
        return queryset


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [
        'email', 'full_name', 'role', 'phone_number',
        'created_at', 'is_active_display', 'days_since_registration',
    ]
    list_filter = ['role', 'is_active', 'date_joined']
    search_fields = ['email', 'full_name', 'phone_number']
    list_display_links = ['email', 'full_name']
    readonly_fields = ['created_at', 'last_login', 'date_joined']
    ordering = ['-created_at']

    fieldsets = (
        ('Основная информация', {
            'fields': ('email', 'full_name', 'role', 'phone_number')
        }),
        ('Дополнительно', {
            'fields': ('avatar_url', 'created_at', 'is_active')
        }),
        ('Права доступа', {
            'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        ('Важные даты', {
            'fields': ('last_login', 'date_joined')
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'password1', 'password2', 'role'),
        }),
    )

    filter_horizontal = ['groups', 'user_permissions']

    @admin.display(description='Активен', boolean=True)
    def is_active_display(self, obj):
        return obj.is_active

    @admin.display(description='Дней на платформе')
    def days_since_registration(self, obj):
        delta = timezone.now() - obj.created_at
        return delta.days

    def get_queryset(self, request):
        return super().get_queryset(request).select_related()


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'vacancies_count']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ['name']}
    readonly_fields = ['vacancies_count']

    @admin.display(description='Количество вакансий')
    def vacancies_count(self, obj):
        return obj.vacancies.count()

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _vacancies_count=Count('vacancies')
        )


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'created_at', 'is_new_badge']
    list_filter = ['category']
    search_fields = ['name']
    date_hierarchy = 'created_at'

    @admin.display(description='Новый?', boolean=True)
    def is_new_badge(self, obj):
        return obj.is_new


class VacancySkillInline(admin.TabularInline):
    model = VacancySkill
    extra = 1
    raw_id_fields = ['skill']


class VacancyInline(admin.TabularInline):
    model = Vacancy
    extra = 0
    fields = ['title', 'is_active', 'employment_type', 'created_at']
    readonly_fields = ['created_at']
    raw_id_fields = ['category']
    show_change_link = True


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'owner_link', 'city', 'verified',
        'vacancies_count', 'created_at', 'trust_badge',
    ]
    list_filter = ['verified', 'city']
    search_fields = ['name', 'description', 'city', 'owner__email']
    list_display_links = ['name']
    raw_id_fields = ['owner']
    readonly_fields = ['created_at', 'vacancies_count']
    date_hierarchy = 'created_at'
    inlines = [VacancyInline]

    fieldsets = (
        ('Основная информация', {'fields': ('owner', 'name', 'description')}),
        ('Контакты', {'fields': ('website', 'city')}),
        ('Логотип', {'fields': ('logo_url',)}),
        ('Статус', {'fields': ('verified', 'created_at', 'vacancies_count')}),
    )

    @admin.display(description='Владелец')
    def owner_link(self, obj):
        url = reverse('admin:recruitment_user_change', args=[obj.owner.id])
        return format_html('<a href="{}">{}</a>', url, obj.owner.full_name or obj.owner.email)

    @admin.display(description='Вакансий')
    def vacancies_count(self, obj):
        return obj.vacancies.count()

    @admin.display(description='Надёжный работодатель', boolean=True)
    def trust_badge(self, obj):
        return obj.is_trusted

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner').annotate(
            _vacancies_count=Count('vacancies')
        )


class ApplicationInline(admin.TabularInline):
    model = Application
    extra = 0
    fields = ['candidate_link', 'status', 'created_at']
    readonly_fields = ['candidate_link', 'created_at']
    raw_id_fields = ['candidate']
    show_change_link = True

    @admin.display(description='Кандидат')
    def candidate_link(self, obj):
        url = reverse('admin:recruitment_user_change', args=[obj.candidate.id])
        return format_html('<a href="{}">{}</a>', url, obj.candidate.full_name or obj.candidate.email)


@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'company_link', 'category', 'salary_range_display',
        'employment_type', 'is_active', 'views_count', 'created_at',
    ]
    list_filter = [
        'is_active', 'employment_type', 'experience', 'category',
        ('company', admin.RelatedOnlyFieldListFilter),
        VerifiedCompanyFilter,
    ]
    search_fields = [
        'title', 'description',
        'company__name',
        'location',
    ]
    list_display_links = ['title']
    raw_id_fields = ['company', 'category']
    readonly_fields = ['views_count', 'created_at', 'updated_at', 'salary_range_display']
    date_hierarchy = 'created_at'
    inlines = [VacancySkillInline, ApplicationInline]

    fieldsets = (
        ('Основная информация', {'fields': ('company', 'category', 'title', 'description')}),
        ('Зарплата', {'fields': ('salary_from', 'salary_to', 'salary_range_display')}),
        ('Детали', {'fields': ('employment_type', 'location', 'experience')}),
        ('Требования', {'fields': ('skills_required', 'requirements')}),
        ('Статус и статистика', {'fields': ('is_active', 'views_count', 'created_at', 'updated_at')}),
    )

    @admin.display(description='Компания')
    def company_link(self, obj):
        url = reverse('admin:recruitment_company_change', args=[obj.company.id])
        return format_html('<a href="{}">{}</a>', url, obj.company.name)

    @admin.display(description='Зарплата')
    def salary_range_display(self, obj):
        return obj.salary_range

    actions = ['activate_vacancies', 'deactivate_vacancies']

    @admin.action(description='Активировать выбранные вакансии')
    def activate_vacancies(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'Активировано {updated} вакансий')

    @admin.action(description='Деактивировать выбранные вакансии')
    def deactivate_vacancies(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'Деактивировано {updated} вакансий')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('company', 'category')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'vacancy_link', 'candidate_link', 'status_colored',
        'has_cover_letter', 'created_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = [
        'vacancy__title',
        'candidate__email',
        'candidate__full_name',
    ]
    list_display_links = ['id', 'vacancy_link']
    raw_id_fields = ['vacancy', 'candidate']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Основная информация', {'fields': ('vacancy', 'candidate', 'status')}),
        ('Детали', {'fields': ('cover_letter',)}),
        ('Дата создания', {'fields': ('created_at',)}),
    )

    @admin.display(description='Вакансия')
    def vacancy_link(self, obj):
        url = reverse('admin:recruitment_vacancy_change', args=[obj.vacancy.id])
        return format_html('<a href="{}">{}</a>', url, obj.vacancy.title)

    @admin.display(description='Кандидат')
    def candidate_link(self, obj):
        url = reverse('admin:recruitment_user_change', args=[obj.candidate.id])
        return format_html(
            '<a href="{}">{}</a>', url, obj.candidate.full_name or obj.candidate.email
        )

    @admin.display(description='Статус')
    def status_colored(self, obj):
        colors = {
            'pending': 'orange',
            'reviewed': 'blue',
            'interview': 'green',
            'rejected': 'red',
            'accepted': 'darkgreen',
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(obj.status, 'black'),
            obj.get_status_display(),
        )

    @admin.display(description='С письмом', boolean=True)
    def has_cover_letter(self, obj):
        return bool(obj.cover_letter)

    actions = ['mark_as_reviewed', 'mark_as_interview', 'mark_as_rejected']

    @admin.action(description='Отметить как просмотренные')
    def mark_as_reviewed(self, request, queryset):
        updated = queryset.update(status='reviewed')
        self.message_user(request, f'Обновлено {updated} откликов')

    @admin.action(description='Пригласить на собеседование')
    def mark_as_interview(self, request, queryset):
        updated = queryset.update(status='interview')
        self.message_user(request, f'Обновлено {updated} откликов')

    @admin.action(description='Отказать')
    def mark_as_rejected(self, request, queryset):
        updated = queryset.update(status='rejected')
        self.message_user(request, f'Обновлено {updated} откликов')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('vacancy', 'candidate')


@admin.register(CandidateProfile)
class CandidateProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'position', 'city', 'experience_years', 'updated_at']
    list_filter = ['city']
    search_fields = ['user__email', 'user__full_name', 'position', 'city']
    raw_id_fields = ['user']
    readonly_fields = ['created_at', 'updated_at']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['author', 'company', 'vacancy', 'rating', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'created_at']
    search_fields = ['author__email', 'company__name', 'vacancy__title', 'comment']
    raw_id_fields = ['author', 'company', 'vacancy']
    readonly_fields = ['created_at']
    actions = ['approve_reviews', 'hide_reviews']

    @admin.action(description='Одобрить выбранные отзывы')
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)

    @admin.action(description='Скрыть выбранные отзывы')
    def hide_reviews(self, request, queryset):
        queryset.update(is_approved=False)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('author', 'company', 'vacancy')



from django.http import HttpResponse
import io
import os


def _register_pdf_font():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_candidates = [
        os.path.join(os.path.dirname(__file__), 'fonts', 'DejaVuSans.ttf'),
        '/Library/Fonts/Arial Unicode.ttf',
        '/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
    ]

    for font_path in font_candidates:
        if os.path.exists(font_path):
            pdfmetrics.registerFont(TTFont('WorkletPDF', font_path))
            return 'WorkletPDF'

    return 'Helvetica'


def _draw_wrapped_line(pdf, text, x, y, max_width, font_name, font_size, line_height):
    from reportlab.pdfbase.pdfmetrics import stringWidth

    words = str(text).split()
    line = ''
    used_lines = 0

    for word in words:
        candidate = f'{line} {word}'.strip()
        if stringWidth(candidate, font_name, font_size) <= max_width:
            line = candidate
            continue
        if line:
            pdf.drawString(x, y, line)
            y -= line_height
            used_lines += 1
        line = word

    if line:
        pdf.drawString(x, y, line)
        y -= line_height
        used_lines += 1

    return y, used_lines

def generate_vacancy_pdf(modeladmin, request, queryset):
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4

        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        left_margin = 48
        right_margin = 48
        content_width = width - left_margin - right_margin
        font_name = _register_pdf_font()

        y = height - 54
        p.setFont(font_name, 16)
        p.drawString(50, y, 'Список вакансий')
        y -= 12
        p.line(left_margin, y, width - right_margin, y)
        y -= 24

        for vacancy in queryset:
            if y < 120:
                p.showPage()
                y = height - 54
            p.setFont(font_name, 12)
            y, _ = _draw_wrapped_line(
                p,
                f'{vacancy.title} — {vacancy.company.name}',
                left_margin,
                y,
                content_width,
                font_name,
                12,
                16,
            )
            y -= 4
            p.setFont(font_name, 10)
            y, _ = _draw_wrapped_line(
                p,
                f'Зарплата: {vacancy.salary_range}',
                left_margin + 16,
                y,
                content_width - 16,
                font_name,
                10,
                14,
            )
            y, _ = _draw_wrapped_line(
                p,
                f'Тип: {vacancy.get_employment_type_display()}',
                left_margin + 16,
                y,
                content_width - 16,
                font_name,
                10,
                14,
            )
            y -= 8
            p.setStrokeColorRGB(0.86, 0.88, 0.92)
            p.line(left_margin, y, width - right_margin, y)
            p.setStrokeColorRGB(0, 0, 0)
            y -= 14

        p.save()
        buffer.seek(0)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="vacancies.pdf"'
        return response

    except ImportError:
        modeladmin.message_user(request, 'Установите reportlab: pip install reportlab', level='error')

generate_vacancy_pdf.short_description = 'Скачать PDF список вакансий'

VacancyAdmin.actions = ['activate_vacancies', 'deactivate_vacancies', generate_vacancy_pdf]
