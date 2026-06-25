import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('recruitment', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='application',
            name='created_at',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Дата отклика'),
        ),
        migrations.AlterField(
            model_name='company',
            name='created_at',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Дата регистрации компании'),
        ),
        migrations.AlterField(
            model_name='skill',
            name='category',
            field=models.CharField(choices=[('hard', 'Hard Skills'), ('soft', 'Soft Skills'), ('language', 'Языки'), ('other', 'Другое')], default='other', max_length=50, verbose_name='Категория навыка'),
        ),
        migrations.AlterField(
            model_name='skill',
            name='created_at',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Дата добавления'),
        ),
        migrations.AlterField(
            model_name='user',
            name='created_at',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Дата регистрации'),
        ),
        migrations.AlterField(
            model_name='vacancy',
            name='category',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='vacancies', to='recruitment.category', verbose_name='Категория'),
        ),
        migrations.AlterField(
            model_name='vacancy',
            name='created_at',
            field=models.DateTimeField(default=django.utils.timezone.now, verbose_name='Дата публикации'),
        ),
        migrations.AlterField(
            model_name='vacancy',
            name='employment_type',
            field=models.CharField(choices=[('full', 'Полная занятость'), ('part', 'Частичная занятость'), ('remote', 'Удалённая работа'), ('internship', 'Стажировка'), ('project', 'Проектная работа')], default='full', max_length=20, verbose_name='Тип занятости'),
        ),
        migrations.AlterField(
            model_name='vacancy',
            name='experience',
            field=models.CharField(choices=[('no', 'Без опыта'), ('1-3', '1–3 года'), ('3-5', '3–5 лет'), ('5+', 'Более 5 лет')], default='no', max_length=20, verbose_name='Опыт работы'),
        ),
        migrations.AlterField(
            model_name='vacancy',
            name='skills_required',
            field=models.TextField(blank=True, verbose_name='Требуемые навыки (текст)'),
        ),
        migrations.CreateModel(
            name='VacancySkill',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('level', models.CharField(choices=[('basic', 'Базовый'), ('intermediate', 'Средний'), ('advanced', 'Продвинутый'), ('expert', 'Эксперт')], default='intermediate', max_length=20, verbose_name='Требуемый уровень')),
                ('is_required', models.BooleanField(default=True, verbose_name='Обязателен')),
                ('skill', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vacancy_skills', to='recruitment.skill', verbose_name='Навык')),
                ('vacancy', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vacancy_skills', to='recruitment.vacancy', verbose_name='Вакансия')),
            ],
            options={
                'verbose_name': 'Навык вакансии',
                'verbose_name_plural': 'Навыки вакансий',
                'unique_together': {('vacancy', 'skill')},
            },
        ),
        migrations.AddField(
            model_name='vacancy',
            name='skills',
            field=models.ManyToManyField(blank=True, related_name='vacancies', through='recruitment.VacancySkill', through_fields=('vacancy', 'skill'), to='recruitment.skill', verbose_name='Навыки'),
        ),
    ]
