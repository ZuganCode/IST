from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class City(models.Model):
    name = models.CharField(max_length=120, verbose_name='Название')

    class Meta:
        verbose_name = 'Город'
        verbose_name_plural = 'Города'

    def __str__(self):
        return self.name


class Theater(models.Model):
    name = models.CharField(max_length=200, verbose_name='Название театра')
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name='theaters')

    class Meta:
        verbose_name = 'Театр'
        verbose_name_plural = 'Театры'

    def __str__(self):
        return self.name


class Gender(models.Model):
    name = models.CharField(max_length=50, verbose_name='Пол')

    class Meta:
        verbose_name = 'Пол сотрудника'
        verbose_name_plural = 'Пол сотрудника'

    def __str__(self):
        return self.name


class Rank(models.Model):
    name = models.CharField(max_length=120, verbose_name='Звание')

    class Meta:
        verbose_name = 'Звание'
        verbose_name_plural = 'Звания'

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=120, verbose_name='Категория')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Voice(models.Model):
    name = models.CharField(max_length=120, verbose_name='Голос')

    class Meta:
        verbose_name = 'Голос'
        verbose_name_plural = 'Голоса'

    def __str__(self):
        return self.name


class Employee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='employee_profile',
        verbose_name='Учётная запись',
    )
    gender = models.ForeignKey(Gender, on_delete=models.PROTECT)
    rank = models.ForeignKey(Rank, on_delete=models.PROTECT, verbose_name='Звание')
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    voice = models.ForeignKey(Voice, on_delete=models.PROTECT, verbose_name='Голос')
    last_name = models.CharField(max_length=100, verbose_name='Фамилия')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    middle_name = models.CharField(max_length=100, blank=True, verbose_name='Отчество')
    birth_date = models.DateField(verbose_name='Дата рождения')
    height = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Рост')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Телефон')
    email = models.EmailField(blank=True, verbose_name='Email')
    is_active = models.BooleanField(default=True, verbose_name='Работает')

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        return ' '.join(parts)


class Tour(models.Model):
    theater = models.ForeignKey(Theater, on_delete=models.PROTECT, related_name='tours')
    start_date = models.DateField(verbose_name='Дата начала')
    end_date = models.DateField(verbose_name='Дата окончания')
    employees = models.ManyToManyField(
        Employee,
        through='TourEmployee',
        related_name='tours',
        blank=True,
    )

    class Meta:
        verbose_name = 'Гастроли'
        verbose_name_plural = 'Гастроли'

    def __str__(self):
        return f'Гастроли {self.theater} ({self.start_date:%d.%m.%Y})'


class TourEmployee(models.Model):
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)

    class Meta:
        verbose_name = 'Участник гастролей'
        verbose_name_plural = 'Участники гастролей'
        unique_together = ('tour', 'employee')


class Genre(models.Model):
    name = models.CharField(max_length=120, verbose_name='Жанр')

    class Meta:
        verbose_name = 'Жанр спектакля'
        verbose_name_plural = 'Жанры спектаклей'

    def __str__(self):
        return self.name


class TargetAudience(models.Model):
    name = models.CharField(max_length=120, verbose_name='Аудитория')

    class Meta:
        verbose_name = 'Целевая аудитория'
        verbose_name_plural = 'Целевые аудитории'

    def __str__(self):
        return self.name


class Play(models.Model):
    title = models.CharField(max_length=200, verbose_name='Название')
    author = models.CharField(max_length=200, verbose_name='Автор')
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT)
    audience = models.ForeignKey(
        TargetAudience,
        on_delete=models.PROTECT,
        verbose_name='Целевая аудитория',
    )
    description = models.TextField(blank=True, verbose_name='Описание')
    is_active = models.BooleanField(default=True, verbose_name='В репертуаре')

    class Meta:
        verbose_name = 'Спектакль'
        verbose_name_plural = 'Спектакли'

    def __str__(self):
        return self.title


class RoleType(models.Model):
    name = models.CharField(max_length=120, verbose_name='Тип роли')

    class Meta:
        verbose_name = 'Тип роли'
        verbose_name_plural = 'Типы ролей'

    def __str__(self):
        return self.name


class Role(models.Model):
    play = models.ForeignKey(Play, on_delete=models.CASCADE, related_name='roles')
    role_type = models.ForeignKey(RoleType, on_delete=models.PROTECT)
    name = models.CharField(max_length=150, verbose_name='Название роли')
    is_understudy = models.BooleanField(default=False, verbose_name='Дублёр')

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        suffix = ' (дублёр)' if self.is_understudy else ''
        return f'{self.name}{suffix}'


class RoleAssignment(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='assignments')
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='role_assignments',
    )
    assigned_at = models.DateField(default=timezone.localdate, verbose_name='Дата назначения')
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'Назначение роли'
        verbose_name_plural = 'Назначения ролей'
        unique_together = ('role', 'employee')

    def __str__(self):
        return f'{self.employee} — {self.role}'


class EventType(models.Model):
    name = models.CharField(max_length=120, verbose_name='Тип события')
    price_multiplier = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal('1.00'),
        verbose_name='Коэффициент цены',
    )

    class Meta:
        verbose_name = 'Тип события'
        verbose_name_plural = 'Типы событий'

    def __str__(self):
        return self.name


class Hall(models.Model):
    name = models.CharField(max_length=120, verbose_name='Название зала')

    class Meta:
        verbose_name = 'Зал'
        verbose_name_plural = 'Залы'

    def __str__(self):
        return self.name


class Row(models.Model):
    number = models.PositiveSmallIntegerField(verbose_name='Номер ряда')

    class Meta:
        verbose_name = 'Ряд'
        verbose_name_plural = 'Ряды'
        ordering = ['number']

    def __str__(self):
        return f'Ряд {self.number}'


class Seat(models.Model):
    number = models.PositiveSmallIntegerField(verbose_name='Номер места')

    class Meta:
        verbose_name = 'Место'
        verbose_name_plural = 'Места'
        ordering = ['number']

    def __str__(self):
        return f'Место {self.number}'


class HallSeat(models.Model):
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='seats')
    row = models.ForeignKey(Row, on_delete=models.CASCADE)
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE)

    class Meta:
        verbose_name = 'Место в зале'
        verbose_name_plural = 'Места в зале'
        unique_together = ('hall', 'row', 'seat')

    def __str__(self):
        return f'{self.hall}, ряд {self.row.number}, место {self.seat.number}'


class Performance(models.Model):
    play = models.ForeignKey(Play, on_delete=models.PROTECT, related_name='performances')
    hall = models.ForeignKey(Hall, on_delete=models.PROTECT, related_name='performances')
    event_type = models.ForeignKey(EventType, on_delete=models.PROTECT)
    date = models.DateField(verbose_name='Дата')
    time = models.TimeField(verbose_name='Время')
    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Базовая цена',
    )

    class Meta:
        verbose_name = 'Сеанс'
        verbose_name_plural = 'Сеансы'
        ordering = ['date', 'time']

    def __str__(self):
        return f'{self.play} — {self.date:%d.%m.%Y} {self.time:%H:%M}'

    @property
    def ticket_price(self):
        return (self.base_price * self.event_type.price_multiplier).quantize(Decimal('0.01'))

    def clean(self):
        super().clean()
        overlapping = Performance.objects.filter(
            hall=self.hall,
            date=self.date,
            time=self.time,
        ).exclude(pk=self.pk)
        if overlapping.exists():
            raise ValidationError('В этом зале уже запланирован сеанс на указанное время.')


class Customer(models.Model):
    last_name = models.CharField(max_length=100, verbose_name='Фамилия')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    middle_name = models.CharField(max_length=100, blank=True, verbose_name='Отчество')
    phone = models.CharField(max_length=30, blank=True)

    class Meta:
        verbose_name = 'Покупатель'
        verbose_name_plural = 'Покупатели'

    def __str__(self):
        return f'{self.last_name} {self.first_name}'


class Subscription(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='subscriptions')
    issued_at = models.DateField(default=timezone.localdate, verbose_name='Дата выпуска')
    expires_at = models.DateField(verbose_name='Дата окончания')
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('10.00'),
        verbose_name='Скидка, %',
    )

    class Meta:
        verbose_name = 'Абонемент'
        verbose_name_plural = 'Абонементы'

    def __str__(self):
        return f'Абонемент #{self.pk} — {self.customer}'

    @property
    def is_valid(self):
        return self.expires_at >= timezone.localdate()


class Ticket(models.Model):
    performance = models.ForeignKey(
        Performance,
        on_delete=models.PROTECT,
        related_name='tickets',
    )
    hall_seat = models.ForeignKey(HallSeat, on_delete=models.PROTECT, related_name='tickets')
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    sold_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sold_tickets',
    )
    sold_at = models.DateTimeField(default=timezone.now, verbose_name='Дата продажи')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена')
    is_cancelled = models.BooleanField(default=False, verbose_name='Отменён')

    class Meta:
        verbose_name = 'Билет'
        verbose_name_plural = 'Билеты'
        constraints = [
            models.UniqueConstraint(
                fields=['performance', 'hall_seat'],
                condition=Q(is_cancelled=False),
                name='unique_active_ticket_per_seat',
            ),
        ]

    def __str__(self):
        return f'Билет {self.pk} — {self.performance}'


class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=100)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Журнал аудита'
        verbose_name_plural = 'Журнал аудита'
        ordering = ['-created_at']
