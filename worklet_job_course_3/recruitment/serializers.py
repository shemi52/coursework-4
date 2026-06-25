from rest_framework import serializers
from .models import (
    User, Category, Skill, Company, Vacancy, VacancySkill, Application,
    CandidateProfile, Review,
)


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'password', 'full_name', 'phone_number', 'role']

    def validate_role(self, value):
        if value not in ['candidate', 'employer']:
            raise serializers.ValidationError('Можно зарегистрироваться как соискатель или работодатель.')
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'full_name', 'phone_number', 'role']
        read_only_fields = ['id', 'email', 'username', 'role']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'name', 'category']


class VacancySkillSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source='skill.name', read_only=True)
    level_display = serializers.CharField(source='get_level_display', read_only=True)

    class Meta:
        model = VacancySkill
        fields = ['skill_name', 'level', 'level_display', 'is_required']


class CompanyShortSerializer(serializers.ModelSerializer):
    logo_url_full = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = ['id', 'name', 'city', 'logo_url_full', 'verified']

    def get_logo_url_full(self, obj):
        request = self.context.get('request')
        if obj.logo and request:
            return request.build_absolute_uri(obj.logo.url)
        return None


class CompanySerializer(serializers.ModelSerializer):
    logo_url_full = serializers.SerializerMethodField()
    vacancy_count = serializers.IntegerField(read_only=True)
    avg_salary = serializers.FloatField(read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'description', 'city', 'website',
            'logo_url_full', 'verified', 'is_trusted',
            'created_at', 'vacancy_count', 'avg_salary', 'avg_rating', 'is_owner',
        ]

    def get_logo_url_full(self, obj):
        request = self.context.get('request')
        if obj.logo and request:
            return request.build_absolute_uri(obj.logo.url)
        return None

    def get_is_owner(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.owner_id == request.user.id
        return False


class CompanyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'description', 'city', 'website', 'logo', 'logo_url']


class VacancyListSerializer(serializers.ModelSerializer):
    company = CompanyShortSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    salary_range = serializers.CharField(read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)
    experience_display = serializers.CharField(source='get_experience_display', read_only=True)
    applications_count = serializers.IntegerField(read_only=True)
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Vacancy
        fields = [
            'id', 'title', 'company', 'category',
            'salary_from', 'salary_to', 'salary_range',
            'employment_type', 'employment_type_display',
            'experience', 'experience_display',
            'location', 'is_active', 'views_count',
            'applications_count', 'created_at', 'is_owner',
        ]

    def get_is_owner(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.company.owner_id == request.user.id
        return False


class VacancyDetailSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    skills = VacancySkillSerializer(source='vacancy_skills', many=True, read_only=True)
    salary_range = serializers.CharField(read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)
    experience_display = serializers.CharField(source='get_experience_display', read_only=True)
    applications_count = serializers.IntegerField(read_only=True)
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Vacancy
        fields = [
            'id', 'title', 'description', 'requirements', 'skills_required',
            'company', 'category', 'skills',
            'salary_from', 'salary_to', 'salary_range',
            'employment_type', 'employment_type_display',
            'experience', 'experience_display',
            'location', 'is_active', 'views_count', 'created_at', 'is_owner',
            'updated_at', 'applications_count',
        ]

    def get_is_owner(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.company.owner_id == request.user.id
        return False


class VacancyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vacancy
        fields = [
            'id', 'title', 'description', 'requirements', 'skills_required',
            'category', 'salary_from', 'salary_to',
            'employment_type', 'experience', 'location', 'is_active',
        ]

    def validate(self, attrs):
        salary_from = attrs.get('salary_from')
        salary_to = attrs.get('salary_to')
        if salary_from is not None and salary_to is not None and salary_to < salary_from:
            raise serializers.ValidationError('Верхняя граница зарплаты не может быть меньше нижней.')
        return attrs


class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['cover_letter', 'resume']


class ApplicationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['status']

    def validate_status(self, value):
        allowed = [choice[0] for choice in Application.STATUS_CHOICES]
        if value not in allowed:
            raise serializers.ValidationError('Неверный статус отклика.')
        return value


class ApplicationSerializer(serializers.ModelSerializer):
    vacancy_title = serializers.CharField(source='vacancy.title', read_only=True)
    vacancy_id = serializers.IntegerField(source='vacancy.id', read_only=True)
    company_name = serializers.CharField(source='vacancy.company.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    candidate_name = serializers.CharField(source='candidate.full_name', read_only=True)
    resume_url = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            'id', 'vacancy_id', 'vacancy_title', 'company_name',
            'candidate_name', 'status', 'status_display', 'cover_letter',
            'resume_url', 'created_at',
        ]

    def get_resume_url(self, obj):
        request = self.context.get('request')
        if obj.resume and request:
            return request.build_absolute_uri(obj.resume.url)
        return None


class VacancyWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vacancy
        fields = [
            'id', 'title', 'description', 'requirements', 'skills_required',
            'category', 'salary_from', 'salary_to',
            'employment_type', 'experience', 'location', 'is_active',
        ]

    def validate(self, attrs):
        salary_from = attrs.get('salary_from')
        salary_to = attrs.get('salary_to')
        if self.instance:
            salary_from = salary_from if salary_from is not None else self.instance.salary_from
            salary_to = salary_to if salary_to is not None else self.instance.salary_to
        if salary_from is not None and salary_to is not None and salary_to < salary_from:
            raise serializers.ValidationError('Верхняя граница зарплаты не может быть меньше нижней.')
        return attrs


class CompanyWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'description', 'website', 'city', 'logo', 'logo_url']


class CandidateProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    full_name = serializers.CharField(source='user.full_name', read_only=True)
    resume_url = serializers.SerializerMethodField()

    class Meta:
        model = CandidateProfile
        fields = [
            'id', 'email', 'full_name', 'position', 'city',
            'experience_years', 'education', 'about', 'resume', 'resume_url',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'email', 'full_name', 'created_at', 'updated_at']

    def get_resume_url(self, obj):
        request = self.context.get('request')
        if obj.resume and request:
            return request.build_absolute_uri(obj.resume.url)
        return None


class ReviewSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.full_name', read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'author_name', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'author_name', 'created_at']
