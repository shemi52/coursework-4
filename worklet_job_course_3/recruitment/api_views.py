from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Count, Avg, Sum, Q
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import (
    Category, Company, Vacancy, Application, CandidateProfile,
    Review,
)
from .filters import VacancyFilter
from .serializers import (
    CategorySerializer, CompanySerializer, CompanyCreateSerializer,
    VacancyListSerializer, VacancyDetailSerializer, VacancyCreateSerializer,
    ApplicationSerializer, ApplicationCreateSerializer, ApplicationUpdateSerializer,
    CandidateProfileSerializer,
    ReviewSerializer, UserProfileSerializer, UserRegistrationSerializer,
)


def has_duplicate_active_vacancy(company, title, description, vacancy_id=None):
    qs = Vacancy.objects.filter(
        company=company,
        title=title,
        description=description,
        is_active=True,
    )
    if vacancy_id:
        qs = qs.exclude(pk=vacancy_id)
    return qs.exists()


def can_manage_vacancy(user, vacancy):
    return user.is_authenticated and (
        user.is_superuser
        or user.role == 'admin'
        or vacancy.company.owner_id == user.id
    )


class VacancyListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = Vacancy.objects.active_vacancies().with_company_info()
        qs = qs.annotate(applications_count=Count('applications'))

        search = request.GET.get('search')
        if search:
            if request.GET.get('match_case'):
                qs = qs.filter(
                    Q(title__contains=search)
                    | Q(description__contains=search)
                    | Q(company__name__contains=search)
                )
            else:
                qs = qs.filter(
                    Q(title__icontains=search)
                    | Q(description__icontains=search)
                    | Q(company__name__icontains=search)
                    | Q(company__city__icontains=search)
                )
        qs = VacancyFilter(request.GET, queryset=qs).qs
        order = request.GET.get('order', '-created_at')
        if order in ['-created_at', 'created_at', '-salary_from', 'salary_from', '-views_count']:
            qs = qs.order_by(order)

        serializer = VacancyListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


class VacancyFilterOptionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        cities = list(
            Company.objects.exclude(city='')
            .order_by('city')
            .values_list('city', flat=True)
            .distinct()
        )
        categories = list(
            Category.objects.values('id', 'name', 'slug')
            .annotate(vacancy_count=Count('vacancies', filter=Q(vacancies__is_active=True)))
            .order_by('name')
        )
        employment_labels = dict(Vacancy.EMPLOYMENT_CHOICES)
        employment_types = [
            {
                'value': row['employment_type'],
                'label': employment_labels.get(row['employment_type'], row['employment_type']),
                'vacancy_count': row['vacancy_count'],
            }
            for row in Vacancy.objects.active_vacancies()
            .values('employment_type')
            .annotate(vacancy_count=Count('id'))
            .order_by('employment_type')
        ]
        return Response({
            'cities': cities,
            'categories': categories,
            'employment_types': employment_types,
        })


class VacancyDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        vacancy = get_object_or_404(
            Vacancy.objects.select_related('company', 'category')
            .prefetch_related('vacancy_skills__skill')
            .annotate(applications_count=Count('applications')),
            pk=pk, is_active=True
        )
        vacancy.increment_views()
        serializer = VacancyDetailSerializer(vacancy, context={'request': request})
        return Response(serializer.data)

    def put(self, request, pk):
        vacancy = get_object_or_404(Vacancy, pk=pk)
        if not can_manage_vacancy(request.user, vacancy):
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = VacancyCreateSerializer(vacancy, data=request.data, partial=True)
        if serializer.is_valid():
            title = serializer.validated_data.get('title', vacancy.title)
            description = serializer.validated_data.get('description', vacancy.description)
            if has_duplicate_active_vacancy(vacancy.company, title, description, vacancy.pk):
                return Response(
                    {'detail': 'У работодателя уже есть активная вакансия с таким названием и описанием.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        vacancy = get_object_or_404(Vacancy, pk=pk)
        if not can_manage_vacancy(request.user, vacancy):
            return Response(status=status.HTTP_403_FORBIDDEN)
        vacancy.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class VacancyCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role not in ['employer', 'admin']:
            return Response(status=status.HTTP_403_FORBIDDEN)
        company = Company.objects.filter(owner=request.user).first()
        if not company:
            return Response({'detail': 'Сначала создайте компанию.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = VacancyCreateSerializer(data=request.data)
        if serializer.is_valid():
            if has_duplicate_active_vacancy(
                company,
                serializer.validated_data.get('title'),
                serializer.validated_data.get('description'),
            ):
                return Response(
                    {'detail': 'У работодателя уже есть активная вакансия с таким названием и описанием.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer.save(company=company)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = Category.objects.all()
        return Response(CategorySerializer(categories, many=True).data)


class CompanyListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        companies = Company.objects.annotate(
            vacancy_count=Count('vacancies', filter=Q(vacancies__is_active=True), distinct=True),
            avg_salary=Avg('vacancies__salary_from'),
            avg_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True)),
        ).select_related('owner').order_by('-vacancy_count')
        return Response(CompanySerializer(companies, many=True, context={'request': request}).data)

    def post(self, request):
        if not request.user.is_authenticated:
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        if request.user.role not in ['employer', 'admin']:
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = CompanyCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(owner=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompanyDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        company = get_object_or_404(
            Company.objects.annotate(
                vacancy_count=Count('vacancies', filter=Q(vacancies__is_active=True), distinct=True),
                avg_salary=Avg('vacancies__salary_from'),
                avg_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True)),
            ).select_related('owner'), pk=pk
        )
        vacancies = Vacancy.objects.filter(company=company, is_active=True).annotate(
            applications_count=Count('applications')
        )
        return Response({
            'company': CompanySerializer(company, context={'request': request}).data,
            'vacancies': VacancyListSerializer(vacancies, many=True, context={'request': request}).data,
        })

    def put(self, request, pk):
        company = get_object_or_404(Company, pk=pk, owner=request.user)
        serializer = CompanyCreateSerializer(company, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        company = get_object_or_404(Company, pk=pk, owner=request.user)
        company.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyCompaniesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        companies = Company.objects.filter(owner=request.user).annotate(
            vacancy_count=Count('vacancies', filter=Q(vacancies__is_active=True), distinct=True),
            avg_salary=Avg('vacancies__salary_from'),
            avg_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True)),
        )
        return Response(CompanySerializer(companies, many=True, context={'request': request}).data)


class ApplicationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        apps = request.user.applications.select_related('vacancy__company').order_by('-created_at')
        if request.GET.get('hide_rejected'):
            apps = apps.exclude(status='rejected')
        return Response(ApplicationSerializer(apps, many=True, context={'request': request}).data)


class ApplicationCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, vacancy_pk):
        if request.user.role != 'candidate':
            return Response(
                {'detail': 'Откликаться на вакансии может только соискатель.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        vacancy = get_object_or_404(Vacancy, pk=vacancy_pk, is_active=True)
        if Application.objects.filter(vacancy=vacancy, candidate=request.user).exists():
            return Response({'detail': 'Вы уже откликались на эту вакансию.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = ApplicationCreateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(vacancy=vacancy, candidate=request.user)
            return Response({'detail': 'Отклик отправлен!'}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        application = get_object_or_404(Application, pk=pk)
        if application.vacancy.company.owner != request.user and application.candidate != request.user:
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = ApplicationUpdateSerializer(application, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(ApplicationSerializer(application, context={'request': request}).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        application = get_object_or_404(Application, pk=pk, candidate=request.user)
        application.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CandidateProfileView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        if request.user.role != 'candidate':
            return Response(status=status.HTTP_403_FORBIDDEN)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        return Response(CandidateProfileSerializer(profile, context={'request': request}).data)

    def put(self, request):
        if request.user.role != 'candidate':
            return Response(status=status.HTTP_403_FORBIDDEN)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        serializer = CandidateProfileSerializer(
            profile, data=request.data, partial=True, context={'request': request}
        )
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompanyReviewListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        company = get_object_or_404(Company, pk=pk)
        reviews = company.reviews.filter(is_approved=True).select_related('author')
        return Response(ReviewSerializer(reviews, many=True).data)

    def post(self, request, pk):
        if not request.user.is_authenticated:
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        if request.user.role != 'candidate':
            return Response(status=status.HTTP_403_FORBIDDEN)
        company = get_object_or_404(Company, pk=pk)
        if Review.objects.filter(author=request.user, company=company).exists():
            return Response(
                {'detail': 'Вы уже оставили отзыв об этой компании.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ReviewSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user, company=company)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VacancyReviewListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        vacancy = get_object_or_404(Vacancy, pk=pk)
        reviews = vacancy.reviews.filter(is_approved=True).select_related('author')
        return Response(ReviewSerializer(reviews, many=True).data)

    def post(self, request, pk):
        if not request.user.is_authenticated:
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        if request.user.role != 'candidate':
            return Response(status=status.HTTP_403_FORBIDDEN)
        vacancy = get_object_or_404(Vacancy, pk=pk)
        if Review.objects.filter(author=request.user, vacancy=vacancy).exists():
            return Response(
                {'detail': 'Вы уже оставили отзыв об этой вакансии.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ReviewSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(author=request.user, vacancy=vacancy)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StatisticsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        total = Vacancy.objects.aggregate(
            total_vacancies=Count('id'),
            total_views=Sum('views_count'),
            avg_salary=Avg('salary_from'),
        )
        top_vacancies = VacancyListSerializer(
            Vacancy.objects.annotate(applications_count=Count('applications')).order_by('-applications_count')[:10],
            many=True, context={'request': request}
        ).data
        by_category = CategorySerializer(
            Category.objects.annotate(
                vacancy_count=Count('vacancies'),
                avg_salary=Avg('vacancies__salary_from'),
            ).order_by('-vacancy_count'),
            many=True
        ).data
        return Response({'total': total, 'top_vacancies': top_vacancies, 'by_category': by_category})


class CompanyCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        if request.user.role not in ['employer', 'admin']:
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = CompanyCreateSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(owner=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompanyEditView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def put(self, request, pk):
        company = get_object_or_404(Company, pk=pk, owner=request.user)
        serializer = CompanyCreateSerializer(
            company, data=request.data, partial=True, context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        company = get_object_or_404(Company, pk=pk, owner=request.user)
        company.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class VacancyCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        from .serializers import VacancyWriteSerializer
        if request.user.role not in ['employer', 'admin']:
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = VacancyWriteSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            company_id = request.data.get('company')
            if company_id:
                company = get_object_or_404(Company, pk=company_id, owner=request.user)
            else:
                company = get_object_or_404(Company, owner=request.user)
            if has_duplicate_active_vacancy(
                company,
                serializer.validated_data.get('title'),
                serializer.validated_data.get('description'),
            ):
                return Response(
                    {'detail': 'У работодателя уже есть активная вакансия с таким названием и описанием.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer.save(company=company)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VacancyEditView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def put(self, request, pk):
        from .serializers import VacancyWriteSerializer
        vacancy = get_object_or_404(Vacancy, pk=pk)
        if not can_manage_vacancy(request.user, vacancy):
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = VacancyWriteSerializer(vacancy, data=request.data, context={'request': request})
        if serializer.is_valid():
            title = serializer.validated_data.get('title', vacancy.title)
            description = serializer.validated_data.get('description', vacancy.description)
            if has_duplicate_active_vacancy(vacancy.company, title, description, vacancy.pk):
                return Response(
                    {'detail': 'У работодателя уже есть активная вакансия с таким названием и описанием.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        vacancy = get_object_or_404(Vacancy, pk=pk)
        if not can_manage_vacancy(request.user, vacancy):
            return Response(status=status.HTTP_403_FORBIDDEN)
        vacancy.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ApplicationUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        application = get_object_or_404(
            Application, pk=pk,
            vacancy__company__owner=request.user
        )
        new_status = request.data.get('status')
        valid_statuses = ['pending', 'reviewed', 'interview', 'rejected', 'accepted']
        if new_status not in valid_statuses:
            return Response({'detail': 'Неверный статус'}, status=status.HTTP_400_BAD_REQUEST)
        application.status = new_status
        application.save(update_fields=['status'])
        from .serializers import ApplicationSerializer
        return Response(ApplicationSerializer(application, context={'request': request}).data)


class MyVacanciesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .serializers import VacancyListSerializer
        vacancies = Vacancy.objects.filter(
            company__owner=request.user
        ).select_related('company', 'category').annotate(
            applications_count=Count('applications')
        ).order_by('-created_at')
        return Response(VacancyListSerializer(vacancies, many=True, context={'request': request}).data)


class MyCompaniesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .serializers import CompanySerializer
        from django.db.models import Count, Avg
        companies = Company.objects.filter(owner=request.user).annotate(
            vacancy_count=Count('vacancies', distinct=True),
            avg_salary=Avg('vacancies__salary_from'),
            avg_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True)),
        )
        return Response(CompanySerializer(companies, many=True, context={'request': request}).data)


class VacancyApplicationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        vacancy = get_object_or_404(Vacancy, pk=pk, company__owner=request.user)
        from .serializers import ApplicationSerializer
        apps = Application.objects.filter(vacancy=vacancy).select_related('candidate').order_by('-created_at')
        return Response(ApplicationSerializer(apps, many=True, context={'request': request}).data)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        from django.contrib.auth import authenticate, login
        email = request.data.get('email')
        password = request.data.get('password')
        user = authenticate(request, username=email, password=password)
        if user:
            login(request, user)
            return Response({
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name or user.email,
                'role': user.role,
            })
        return Response({'detail': 'Неверный email или пароль'}, status=status.HTTP_400_BAD_REQUEST)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserProfileSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.contrib.auth import logout
        logout(request)
        return Response({'detail': 'Вы вышли из системы'})


@method_decorator(ensure_csrf_cookie, name='dispatch')
class MeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            data = UserProfileSerializer(request.user).data
            data['is_authenticated'] = True
            return Response(data)
        return Response({'is_authenticated': False})

    def put(self, request):
        if not request.user.is_authenticated:
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
