import django_filters

from .models import Vacancy


class VacancyFilter(django_filters.FilterSet):
    city = django_filters.CharFilter(field_name='company__city', lookup_expr='icontains')
    category = django_filters.CharFilter(field_name='category__slug')
    employment = django_filters.ChoiceFilter(
        field_name='employment_type',
        choices=Vacancy.EMPLOYMENT_CHOICES,
    )
    experience = django_filters.ChoiceFilter(choices=Vacancy.EXPERIENCE_CHOICES)
    salary_from = django_filters.NumberFilter(field_name='salary_from', lookup_expr='gte')
    salary_to = django_filters.NumberFilter(field_name='salary_to', lookup_expr='lte')
    salary_only = django_filters.BooleanFilter(method='filter_salary_only')

    class Meta:
        model = Vacancy
        fields = [
            'city',
            'category',
            'employment',
            'experience',
            'salary_from',
            'salary_to',
            'salary_only',
        ]

    def filter_salary_only(self, queryset, name, value):
        if value:
            return queryset.exclude(salary_from__isnull=True).exclude(salary_from=0)
        return queryset
