from datetime import date

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def link_users_to_employees(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    Employee = apps.get_model('theater', 'Employee')
    Gender = apps.get_model('theater', 'Gender')
    Rank = apps.get_model('theater', 'Rank')
    Category = apps.get_model('theater', 'Category')
    Voice = apps.get_model('theater', 'Voice')

    gender, _ = Gender.objects.get_or_create(name='Не указан')
    rank, _ = Rank.objects.get_or_create(name='Не указано')
    category, _ = Category.objects.get_or_create(name='Не указана')
    voice, _ = Voice.objects.get_or_create(name='Не указан')

    for user in User.objects.all():
        if Employee.objects.filter(user=user).exists():
            continue
        Employee.objects.create(
            user=user,
            last_name=user.last_name or user.username,
            first_name=user.first_name or '—',
            gender=gender,
            rank=rank,
            category=category,
            voice=voice,
            birth_date=date(1990, 1, 1),
            email=user.email or '',
        )

    for employee in Employee.objects.filter(user__isnull=True):
        username = f"legacy_{employee.pk}"
        user = User.objects.create_user(
            username=username,
            password='changeme123',
            role='employee',
            email=employee.email or '',
        )
        employee.user = user
        employee.save(update_fields=['user_id'])


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('theater', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(link_users_to_employees, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='employee',
            name='user',
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='employee_profile',
                to=settings.AUTH_USER_MODEL,
                verbose_name='Учётная запись',
            ),
        ),
    ]
