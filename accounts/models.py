from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Администратор'
        DIRECTOR = 'director', 'Режиссёр'
        CASHIER = 'cashier', 'Кассир'
        EMPLOYEE = 'employee', 'Сотрудник'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
        verbose_name='Роль',
    )
    is_blocked = models.BooleanField(default=False, verbose_name='Заблокирован')

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    @property
    def role_label(self):
        return self.get_role_display()

    @property
    def employee(self):
        return getattr(self, 'employee_profile', None)
