from django.urls import path
from . import api_views

urlpatterns = [
    path('vacancies/', api_views.VacancyListView.as_view()),
    path('vacancies/options/', api_views.VacancyFilterOptionsView.as_view()),
    path('vacancies/create/', api_views.VacancyCreateView.as_view()),
    path('vacancies/<int:pk>/', api_views.VacancyDetailView.as_view()),
    path('vacancies/<int:pk>/edit/', api_views.VacancyEditView.as_view()),
    path('vacancies/<int:pk>/applications/', api_views.VacancyApplicationsView.as_view()),
    path('vacancies/<int:pk>/reviews/', api_views.VacancyReviewListView.as_view()),
    path('vacancies/<int:vacancy_pk>/apply/', api_views.ApplicationCreateView.as_view()),

    path('companies/', api_views.CompanyListView.as_view()),
    path('companies/create/', api_views.CompanyCreateView.as_view()),
    path('companies/<int:pk>/', api_views.CompanyDetailView.as_view()),
    path('companies/<int:pk>/edit/', api_views.CompanyEditView.as_view()),
    path('companies/<int:pk>/reviews/', api_views.CompanyReviewListView.as_view()),

    path('applications/', api_views.ApplicationListView.as_view()),
    path('applications/<int:pk>/', api_views.ApplicationDetailView.as_view()),
    path('applications/<int:pk>/status/', api_views.ApplicationUpdateView.as_view()),

    path('profile/', api_views.CandidateProfileView.as_view()),
    path('my/vacancies/', api_views.MyVacanciesView.as_view()),
    path('my/companies/', api_views.MyCompaniesView.as_view()),

    path('categories/', api_views.CategoryListView.as_view()),

    path('auth/login/', api_views.LoginView.as_view()),
    path('auth/register/', api_views.RegisterView.as_view()),
    path('auth/logout/', api_views.LogoutView.as_view()),
    path('auth/me/', api_views.MeView.as_view()),
]
