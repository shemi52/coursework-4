from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import Application, Category, Company, Review, User, Vacancy


class RecruitmentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.employer = User.objects.create_user(
            username='employer',
            email='employer@example.com',
            password='password123',
            role='employer',
            full_name='Работодатель',
            phone_number='+79990000001',
        )
        self.other_employer = User.objects.create_user(
            username='other-employer',
            email='other@example.com',
            password='password123',
            role='employer',
            phone_number='+79990000002',
        )
        self.candidate = User.objects.create_user(
            username='candidate',
            email='candidate@example.com',
            password='password123',
            role='candidate',
            full_name='Соискатель',
            phone_number='+79990000003',
        )
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='password123',
            role='admin',
            phone_number='+79990000004',
        )
        self.category = Category.objects.create(name='Разработка', slug='development')
        self.company = Company.objects.create(
            owner=self.employer,
            name='Worklet',
            description='IT-компания',
            city='Москва',
        )
        self.other_company = Company.objects.create(
            owner=self.other_employer,
            name='Other',
            city='Казань',
        )
        self.vacancy = Vacancy.objects.create(
            company=self.company,
            category=self.category,
            title='Python Developer',
            description='Разработка API',
            requirements='Python и Django',
            salary_from=100000,
            salary_to=180000,
            employment_type='remote',
            location='Москва',
        )

    def vacancy_payload(self, title='Backend Developer', description='Разработка backend'):
        return {
            'company': self.company.id,
            'category': self.category.id,
            'title': title,
            'description': description,
            'requirements': 'Python',
            'skills_required': 'Django',
            'salary_from': 120000,
            'salary_to': 200000,
            'employment_type': 'full',
            'experience': '1-3',
            'location': 'Москва',
            'is_active': True,
        }

    def test_vacancy_requires_title_and_description(self):
        vacancy = Vacancy(company=self.company, title='', description='')
        with self.assertRaises(ValidationError):
            vacancy.full_clean()

    def test_salary_range_is_formatted(self):
        self.assertEqual(self.vacancy.salary_range, '100,000 – 180,000 руб.')

    def test_vacancy_list_returns_active_vacancies(self):
        response = self.client.get('/api/vacancies/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['title'], 'Python Developer')

    def test_vacancy_filter_by_category_and_city(self):
        response = self.client.get('/api/vacancies/?category=development&city=Москва')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        empty_response = self.client.get('/api/vacancies/?city=Казань')
        self.assertEqual(len(empty_response.data), 0)

    def test_employer_can_create_vacancy(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post('/api/vacancies/create/', self.vacancy_payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Vacancy.objects.filter(title='Backend Developer').exists())

    def test_duplicate_active_vacancy_is_rejected(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(
            '/api/vacancies/create/',
            self.vacancy_payload('Python Developer', 'Разработка API'),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Vacancy.objects.filter(title='Python Developer').count(), 1)

    def test_other_employer_cannot_delete_vacancy(self):
        self.client.force_authenticate(self.other_employer)
        response = self.client.delete(f'/api/vacancies/{self.vacancy.id}/edit/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Vacancy.objects.filter(pk=self.vacancy.id).exists())

    def test_admin_can_delete_vacancy(self):
        self.client.force_authenticate(self.admin_user)
        response = self.client.delete(f'/api/vacancies/{self.vacancy.id}/edit/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Vacancy.objects.filter(pk=self.vacancy.id).exists())

    def test_candidate_cannot_apply_twice(self):
        self.client.force_authenticate(self.candidate)
        first = self.client.post(
            f'/api/vacancies/{self.vacancy.id}/apply/',
            {'cover_letter': 'Первый отклик'},
            format='json',
        )
        second = self.client.post(
            f'/api/vacancies/{self.vacancy.id}/apply/',
            {'cover_letter': 'Повторный отклик'},
            format='json',
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Application.objects.count(), 1)

    def test_candidate_can_apply_with_session_and_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        client.get('/api/auth/me/')
        login_response = client.post(
            '/api/auth/login/',
            {'email': self.candidate.email, 'password': 'password123'},
            format='json',
        )
        csrf_token = client.cookies['csrftoken'].value
        response = client.post(
            f'/api/vacancies/{self.vacancy.id}/apply/',
            {'cover_letter': 'Отклик через сессию'},
            format='multipart',
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_ORIGIN='http://127.0.0.1:5173',
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Application.objects.filter(
                vacancy=self.vacancy,
                candidate=self.candidate,
            ).exists()
        )

    def test_employer_receives_clear_apply_error(self):
        self.client.force_authenticate(self.employer)
        response = self.client.post(
            f'/api/vacancies/{self.vacancy.id}/apply/',
            {'cover_letter': 'Отклик работодателя'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            response.data['detail'],
            'Откликаться на вакансии может только соискатель.',
        )

    def test_user_registration(self):
        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'new-candidate',
                'email': 'new@example.com',
                'password': 'password123',
                'full_name': 'Новый пользователь',
                'phone_number': '+79990000005',
                'role': 'candidate',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='new@example.com').exists())

    def test_candidate_can_update_profile_and_resume_data(self):
        self.client.force_authenticate(self.candidate)
        response = self.client.put(
            '/api/profile/',
            {
                'position': 'Backend Developer',
                'city': 'Москва',
                'experience_years': 2,
                'education': 'Высшее техническое',
                'about': 'Разрабатываю API',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['education'], 'Высшее техническое')

    def test_review_and_company_average_rating(self):
        self.client.force_authenticate(self.candidate)
        review_response = self.client.post(
            f'/api/companies/{self.company.id}/reviews/',
            {'rating': 5, 'comment': 'Отличная компания'},
            format='json',
        )
        self.assertEqual(review_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)
        self.client.force_authenticate(user=None)
        company_response = self.client.get(f'/api/companies/{self.company.id}/')
        self.assertEqual(company_response.status_code, status.HTTP_200_OK)
        self.assertEqual(company_response.data['company']['avg_rating'], 5.0)
