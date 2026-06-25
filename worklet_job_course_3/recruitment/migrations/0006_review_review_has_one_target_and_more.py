from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('recruitment', '0005_review_candidateprofile_education_and_more'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='review',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('company__isnull', False), ('vacancy__isnull', True)), models.Q(('company__isnull', True), ('vacancy__isnull', False)), _connector='OR'), name='review_has_one_target'),
        ),
        migrations.AddConstraint(
            model_name='review',
            constraint=models.UniqueConstraint(condition=models.Q(('company__isnull', False)), fields=('author', 'company'), name='unique_company_review_per_author'),
        ),
        migrations.AddConstraint(
            model_name='review',
            constraint=models.UniqueConstraint(condition=models.Q(('vacancy__isnull', False)), fields=('author', 'vacancy'), name='unique_vacancy_review_per_author'),
        ),
    ]
