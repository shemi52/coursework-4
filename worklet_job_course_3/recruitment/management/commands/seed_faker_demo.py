from random import randint, sample, seed

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify
from faker import Faker

from recruitment.models import (
    Application,
    Category,
    Company,
    Skill,
    User,
    Vacancy,
    VacancySkill,
)


class Command(BaseCommand):
    help = 'Recreates demo data for the homepage using Faker.'

    def add_arguments(self, parser):
        parser.add_argument('--seed', type=int, default=42)

    @transaction.atomic
    def handle(self, *args, **options):
        seed(options['seed'])
        fake = Faker('ru_RU')
        Faker.seed(options['seed'])

        self._delete_previous_demo_data()

        categories = self._create_categories(fake)
        skills = self._create_skills(fake)
        employers, candidates = self._create_users(fake)
        companies = self._create_companies(fake, employers)
        vacancies = self._create_vacancies(fake, companies, categories)
        self._create_vacancy_skills(vacancies, skills)
        self._create_applications(fake, vacancies, candidates)

        counts = {
            'users': User.objects.count(),
            'categories': Category.objects.count(),
            'skills': Skill.objects.count(),
            'companies': Company.objects.count(),
            'vacancies': Vacancy.objects.count(),
            'vacancy_skills': VacancySkill.objects.count(),
            'applications': Application.objects.count(),
        }
        self.stdout.write(self.style.SUCCESS(f'Faker demo data is ready: {counts}'))

    def _delete_previous_demo_data(self):
        old_titles = [
            'Python backend разработчик',
            'Frontend Vue разработчик',
            'Data analyst',
            'DevOps инженер',
            'Product manager',
            'UI/UX дизайнер',
            'QA engineer',
            'HR specialist',
            'Marketing analyst',
            'Fullstack developer',
        ]
        old_categories = [
            'Backend разработка',
            'Frontend разработка',
            'Data Science',
            'DevOps',
            'Product management',
            'UI/UX дизайн',
            'QA и тестирование',
            'Аналитика',
            'HR и рекрутинг',
            'Маркетинг',
        ]
        old_skills = [
            'Python',
            'Django',
            'Vue.js',
            'PostgreSQL',
            'Docker',
            'REST API',
            'Figma',
            'SQL аналитика',
            'Коммуникация',
            'Английский язык',
        ]

        User.objects.filter(email__endswith='@worklet.test').delete()
        User.objects.filter(email__endswith='@faker.worklet.test').delete()
        Company.objects.filter(name__startswith='Worklet Demo Company').delete()
        Company.objects.filter(name__startswith='Faker Worklet').delete()
        Vacancy.objects.filter(title__in=old_titles).delete()
        Vacancy.objects.filter(title__startswith='Faker:').delete()
        Category.objects.filter(name__in=old_categories).delete()
        Category.objects.filter(slug__startswith='faker-').delete()
        Skill.objects.filter(name__in=old_skills).delete()
        Skill.objects.filter(name__startswith='Faker ').delete()

    def _create_categories(self, fake):
        category_names = [
            fake.unique.job().split()[0].capitalize()
            for _ in range(10)
        ]
        fallback = ['Разработка', 'Аналитика', 'Дизайн', 'Маркетинг', 'Продажи']
        category_names = list(dict.fromkeys(category_names + fallback))[:10]
        categories = []
        for index, name in enumerate(category_names, start=1):
            categories.append(
                Category.objects.create(
                    name=f'Faker {name}',
                    slug=f'faker-{slugify(name, allow_unicode=True)}-{index}',
                )
            )
        return categories

    def _create_skills(self, fake):
        bases = [
            'Python',
            'Django',
            'Vue',
            'PostgreSQL',
            'Docker',
            'Figma',
            'REST API',
            'SQL',
            'Коммуникация',
            'Английский',
        ]
        categories = ['hard', 'hard', 'hard', 'hard', 'hard', 'hard', 'hard', 'hard', 'soft', 'language']
        return [
            Skill.objects.create(name=f'Faker {name}', category=categories[index])
            for index, name in enumerate(bases)
        ]

    def _create_users(self, fake):
        employers = []
        candidates = []
        for index in range(10):
            employers.append(
                User.objects.create_user(
                    username=f'faker_employer_{index + 1}',
                    email=f'employer{index + 1}@faker.worklet.test',
                    password='demo12345',
                    role='employer',
                    full_name=fake.name(),
                    phone_number=fake.phone_number(),
                )
            )
            candidates.append(
                User.objects.create_user(
                    username=f'faker_candidate_{index + 1}',
                    email=f'candidate{index + 1}@faker.worklet.test',
                    password='demo12345',
                    role='candidate',
                    full_name=fake.name(),
                    phone_number=fake.phone_number(),
                )
            )
        return employers, candidates

    def _create_companies(self, fake, employers):
        companies = []
        for index, employer in enumerate(employers, start=1):
            city = fake.city().replace('город ', '')
            companies.append(
                Company.objects.create(
                    owner=employer,
                    name=f'Faker Worklet {fake.company()}',
                    description=fake.paragraph(nb_sentences=3),
                    logo_url=fake.image_url(width=320, height=180),
                    website=fake.url(),
                    city=city,
                    verified=index % 2 == 0,
                )
            )
        return companies

    def _create_vacancies(self, fake, companies, categories):
        employments = [choice[0] for choice in Vacancy.EMPLOYMENT_CHOICES]
        experiences = [choice[0] for choice in Vacancy.EXPERIENCE_CHOICES]
        vacancies = []
        for index in range(10):
            company = companies[index % len(companies)]
            salary_from = randint(45_000, 180_000)
            vacancies.append(
                Vacancy.objects.create(
                    company=company,
                    category=categories[index % len(categories)],
                    title=f'Faker: {fake.job()}',
                    description=fake.paragraph(nb_sentences=5),
                    requirements=fake.paragraph(nb_sentences=3),
                    skills_required=', '.join(fake.words(nb=5)),
                    salary_from=salary_from,
                    salary_to=salary_from + randint(20_000, 90_000),
                    employment_type=employments[index % len(employments)],
                    experience=experiences[index % len(experiences)],
                    location=company.city,
                    is_active=True,
                    views_count=randint(12, 900),
                )
            )
        return vacancies

    def _create_vacancy_skills(self, vacancies, skills):
        levels = [choice[0] for choice in VacancySkill.LEVEL_CHOICES]
        for index, vacancy in enumerate(vacancies):
            for skill in sample(skills, 3):
                VacancySkill.objects.create(
                    vacancy=vacancy,
                    skill=skill,
                    level=levels[(index + skills.index(skill)) % len(levels)],
                    is_required=skills.index(skill) % 2 == 0,
                )

    def _create_applications(self, fake, vacancies, candidates):
        statuses = [choice[0] for choice in Application.STATUS_CHOICES]
        applications = []
        for index, candidate in enumerate(candidates):
            applications.append(
                Application.objects.create(
                    vacancy=vacancies[index % len(vacancies)],
                    candidate=candidate,
                    status=statuses[index % len(statuses)],
                    cover_letter=fake.paragraph(nb_sentences=3),
                )
            )
        return applications
