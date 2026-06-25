from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.urls import reverse
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db.models import Q


class VacancyQuerySet(models.QuerySet):

    def active_vacancies(self):
        return self.filter(is_active=True)

    def with_company_info(self):
        return self.select_related('company', 'category')

    def high_salary(self, min_salary=100_000):
        return self.filter(salary_from__gte=min_salary)


class VacancyManager(models.Manager):

    def get_queryset(self):
        return VacancyQuerySet(self.model, using=self._db)

    def active_vacancies(self):
        return self.get_queryset().active_vacancies()

    def with_company_info(self):
        return self.get_queryset().with_company_info()

    def high_salary(self, min_salary=100_000):
        return self.get_queryset().high_salary(min_salary)


class User(AbstractUser):
    ROLE_CHOICES = [
        ('candidate', 'Соискатель'),
        ('employer', 'Работодатель'),
        ('admin', 'Администратор'),
    ]

    email = models.EmailField(unique=True, verbose_name='Email')
    password_hash = models.CharField(
        max_length=255, verbose_name='Хеш пароля', blank=True
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='candidate',
        verbose_name='Роль',
    )
    full_name = models.CharField(max_length=150, verbose_name='Полное имя', blank=True)
    avatar = models.ImageField(
        upload_to='avatars/', verbose_name='Аватар', blank=True, null=True
    )
    avatar_url = models.URLField(verbose_name='URL аватара', blank=True, null=True)
    phone_number = models.CharField(
        max_length=20,
        verbose_name='Номер телефона',
        blank=True,
        validators=[
            RegexValidator(
                regex=r'^\+?\d{10,15}$',
                message='Введите номер телефона в формате от 10 до 15 цифр.',
            )
        ],
    )
    created_at = models.DateTimeField(
        default=timezone.now, verbose_name='Дата регистрации'
    )

    username = models.CharField(max_length=150, unique=True, verbose_name='Имя пользователя')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['-created_at']

    def __str__(self):
        return self.full_name or self.email

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.email
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('recruitment:user_detail', args=[self.pk])


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name='Название')
    slug = models.CharField(max_length=100, unique=True, verbose_name='Слаг')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('recruitment:category_detail', args=[self.slug])


class Skill(models.Model):
    CATEGORY_CHOICES = [
        ('hard', 'Hard Skills'),
        ('soft', 'Soft Skills'),
        ('language', 'Языки'),
        ('other', 'Другое'),
    ]

    name = models.CharField(max_length=100, unique=True, verbose_name='Название')
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='other',
        verbose_name='Категория навыка',
    )
    created_at = models.DateTimeField(
        default=timezone.now, verbose_name='Дата добавления'
    )

    class Meta:
        verbose_name = 'Навык'
        verbose_name_plural = 'Навыки'
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def is_new(self):
        return (timezone.now() - self.created_at).days < 30


class Company(models.Model):
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='companies',
        verbose_name='Владелец',
        limit_choices_to={'role': 'employer'},
    )
    name = models.CharField(max_length=200, verbose_name='Название')
    description = models.TextField(verbose_name='Описание', blank=True)
    logo = models.ImageField(
        upload_to='logos/', verbose_name='Логотип', blank=True, null=True
    )
    logo_url = models.URLField(verbose_name='URL логотипа', blank=True, null=True)
    website = models.URLField(verbose_name='Веб-сайт', blank=True)
    city = models.CharField(max_length=100, verbose_name='Город', blank=True)
    verified = models.BooleanField(default=False, verbose_name='Верифицирована')
    created_at = models.DateTimeField(
        default=timezone.now, verbose_name='Дата регистрации компании'
    )

    class Meta:
        verbose_name = 'Компания'
        verbose_name_plural = 'Компании'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('recruitment:company_detail', args=[self.pk])

    @property
    def is_trusted(self):
        return (timezone.now() - self.created_at).days >= 100


class VacancySkill(models.Model):
    LEVEL_CHOICES = [
        ('basic', 'Базовый'),
        ('intermediate', 'Средний'),
        ('advanced', 'Продвинутый'),
        ('expert', 'Эксперт'),
    ]

    vacancy = models.ForeignKey(
        'Vacancy',
        on_delete=models.CASCADE,
        related_name='vacancy_skills',
        verbose_name='Вакансия',
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name='vacancy_skills',
        verbose_name='Навык',
    )
    level = models.CharField(
        max_length=20,
        choices=LEVEL_CHOICES,
        default='intermediate',
        verbose_name='Требуемый уровень',
    )
    is_required = models.BooleanField(default=True, verbose_name='Обязателен')

    class Meta:
        verbose_name = 'Навык вакансии'
        verbose_name_plural = 'Навыки вакансий'
        unique_together = ['vacancy', 'skill']

    def __str__(self):
        return f'{self.vacancy.title} — {self.skill.name} ({self.get_level_display()})'


class Vacancy(models.Model):
    EMPLOYMENT_CHOICES = [
        ('full', 'Полная занятость'),
        ('part', 'Частичная занятость'),
        ('remote', 'Удалённая работа'),
        ('internship', 'Стажировка'),
        ('project', 'Проектная работа'),
    ]

    EXPERIENCE_CHOICES = [
        ('no', 'Без опыта'),
        ('1-3', '1–3 года'),
        ('3-5', '3–5 лет'),
        ('5+', 'Более 5 лет'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='vacancies',
        verbose_name='Компания',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vacancies',
        verbose_name='Категория',
    )
    skills = models.ManyToManyField(
        Skill,
        through=VacancySkill,
        through_fields=('vacancy', 'skill'),
        related_name='vacancies',
        verbose_name='Навыки',
        blank=True,
    )
    title = models.CharField(max_length=200, verbose_name='Название')
    description = models.TextField(verbose_name='Описание')
    salary_from = models.IntegerField(
        verbose_name='Зарплата от',
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    salary_to = models.IntegerField(
        verbose_name='Зарплата до',
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_CHOICES,
        default='full',
        verbose_name='Тип занятости',
    )
    location = models.CharField(max_length=200, verbose_name='Местоположение', blank=True)
    experience = models.CharField(
        max_length=20,
        choices=EXPERIENCE_CHOICES,
        default='no',
        verbose_name='Опыт работы',
    )
    skills_required = models.TextField(verbose_name='Требуемые навыки (текст)', blank=True)
    requirements = models.TextField(verbose_name='Требования', blank=True)
    is_active = models.BooleanField(default=True, verbose_name='Активна')
    views_count = models.IntegerField(default=0, verbose_name='Количество просмотров')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='Дата публикации')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    objects = VacancyManager()

    class Meta:
        verbose_name = 'Вакансия'
        verbose_name_plural = 'Вакансии'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['company', 'title', 'description'],
                condition=Q(is_active=True),
                name='unique_active_vacancy_for_company',
            )
        ]

    def __str__(self):
        return f'{self.title} — {self.company.name}'

    def get_absolute_url(self):
        return reverse('recruitment:vacancy_detail', args=[self.pk])

    @property
    def salary_range(self):
        if self.salary_from and self.salary_to:
            return f'{self.salary_from:,} – {self.salary_to:,} руб.'
        elif self.salary_from:
            return f'от {self.salary_from:,} руб.'
        elif self.salary_to:
            return f'до {self.salary_to:,} руб.'
        return 'Не указана'

    def increment_views(self):
        self.views_count += 1
        self.save(update_fields=['views_count'])


class Application(models.Model):
    STATUS_CHOICES = [
        ('pending', 'На рассмотрении'),
        ('reviewed', 'Просмотрено'),
        ('interview', 'Приглашение на собеседование'),
        ('rejected', 'Отказ'),
        ('accepted', 'Принят'),
    ]

    vacancy = models.ForeignKey(
        Vacancy,
        on_delete=models.CASCADE,
        related_name='applications',
        verbose_name='Вакансия',
    )
    candidate = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='applications',
        verbose_name='Кандидат',
        limit_choices_to={'role': 'candidate'},
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Статус',
    )
    cover_letter = models.TextField(verbose_name='Сопроводительное письмо', blank=True)
    resume = models.FileField(
        upload_to='resumes/', verbose_name='Резюме (файл)', blank=True, null=True
    )
    created_at = models.DateTimeField(default=timezone.now, verbose_name='Дата отклика')

    class Meta:
        verbose_name = 'Отклик'
        verbose_name_plural = 'Отклики'
        ordering = ['-created_at']
        unique_together = ['vacancy', 'candidate']

    def __str__(self):
        return f'{self.candidate} → {self.vacancy.title}'

    def get_absolute_url(self):
        return reverse('recruitment:application_detail', args=[self.pk])


class CandidateProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='candidate_profile',
        verbose_name='Пользователь',
        limit_choices_to={'role': 'candidate'},
    )
    position = models.CharField(max_length=200, verbose_name='Желаемая должность', blank=True)
    city = models.CharField(max_length=100, verbose_name='Город', blank=True)
    experience_years = models.PositiveIntegerField(default=0, verbose_name='Опыт в годах')
    education = models.TextField(verbose_name='Образование', blank=True)
    about = models.TextField(verbose_name='О себе', blank=True)
    resume = models.FileField(
        upload_to='candidate_resumes/', verbose_name='Резюме', blank=True, null=True
    )
    created_at = models.DateTimeField(default=timezone.now, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Профиль соискателя'
        verbose_name_plural = 'Профили соискателей'
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user} — {self.position or "резюме"}'


class Review(models.Model):
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Автор',
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Компания',
        null=True,
        blank=True,
    )
    vacancy = models.ForeignKey(
        Vacancy,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Вакансия',
        null=True,
        blank=True,
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Оценка',
    )
    comment = models.TextField(verbose_name='Комментарий')
    is_approved = models.BooleanField(default=True, verbose_name='Одобрен')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(company__isnull=False, vacancy__isnull=True)
                    | Q(company__isnull=True, vacancy__isnull=False)
                ),
                name='review_has_one_target',
            ),
            models.UniqueConstraint(
                fields=['author', 'company'],
                condition=Q(company__isnull=False),
                name='unique_company_review_per_author',
            ),
            models.UniqueConstraint(
                fields=['author', 'vacancy'],
                condition=Q(vacancy__isnull=False),
                name='unique_vacancy_review_per_author',
            ),
        ]

    def __str__(self):
        target = self.company or self.vacancy
        return f'{self.author} → {target}'

