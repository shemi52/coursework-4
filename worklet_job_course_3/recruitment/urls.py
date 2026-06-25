from django.urls import path
from . import views

app_name = 'recruitment'

urlpatterns = [
    path('', views.vacancy_list, name='vacancy_list'),
    path('vacancies/<int:pk>/', views.vacancy_detail, name='vacancy_detail'),
    path('vacancies/<int:vacancy_pk>/apply/', views.apply_to_vacancy, name='apply'),

    path('companies/', views.company_list, name='company_list'),
    path('companies/create/', views.company_create, name='company_create'),
    path('companies/<int:pk>/', views.company_detail, name='company_detail'),
    path('companies/<int:pk>/edit/', views.company_edit, name='company_edit'),
    path('companies/<int:pk>/delete/', views.company_delete, name='company_delete'),

    path('applications/<int:pk>/delete/', views.application_delete, name='application_delete'),
    path('my-applications/', views.my_applications, name='my_applications'),

    path('statistics/', views.statistics_view, name='statistics'),

    path('users/<int:pk>/', views.vacancy_list, name='user_detail'),
    path('categories/<slug:slug>/', views.vacancy_list, name='category_detail'),
]
