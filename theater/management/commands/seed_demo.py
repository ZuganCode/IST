from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from theater.models import (
    Category,
    City,
    Employee,
    EventType,
    Gender,
    Genre,
    Hall,
    HallSeat,
    Performance,
    Play,
    Rank,
    Role,
    RoleAssignment,
    RoleType,
    Row,
    Seat,
    TargetAudience,
    Theater,
    Voice,
)

User = get_user_model()


STAFF = [
    {
        'username': 'admin',
        'role': User.Role.ADMIN,
        'password': 'admin123',
        'last_name': 'Смирнов',
        'first_name': 'Алексей',
        'middle_name': 'Петрович',
    },
    {
        'username': 'director',
        'role': User.Role.DIRECTOR,
        'password': 'director123',
        'last_name': 'Козлова',
        'first_name': 'Мария',
        'middle_name': 'Игоревна',
    },
    {
        'username': 'cashier',
        'role': User.Role.CASHIER,
        'password': 'cashier123',
        'last_name': 'Петров',
        'first_name': 'Дмитрий',
        'middle_name': 'Сергеевич',
    },
    {
        'username': 'actor',
        'role': User.Role.EMPLOYEE,
        'password': 'actor123',
        'last_name': 'Иванов',
        'first_name': 'Иван',
        'middle_name': 'Иванович',
    },
]


class Command(BaseCommand):
    help = 'Заполнение демонстрационными данными'

    def handle(self, *args, **options):
        city, _ = City.objects.get_or_create(name='Москва')
        Theater.objects.get_or_create(name='Государственный драматический театр', city=city)

        gender_m, _ = Gender.objects.get_or_create(name='Мужской')
        gender_f, _ = Gender.objects.get_or_create(name='Женский')
        rank, _ = Rank.objects.get_or_create(name='Заслуженный артист')
        Rank.objects.get_or_create(name='Народный артист')
        Rank.objects.get_or_create(name='Артист')
        categories = [
            'Артист высшей категории',
            'Артист первой категории',
            'Артист второй категории',
        ]
        for cat_name in categories:
            Category.objects.get_or_create(name=cat_name)
        category = Category.objects.get(name='Артист высшей категории')
        voice_baritone, _ = Voice.objects.get_or_create(name='Баритон')
        voice_soprano, _ = Voice.objects.get_or_create(name='Сопрано')
        genre, _ = Genre.objects.get_or_create(name='Драма')
        Genre.objects.get_or_create(name='Комедия')
        audience, _ = TargetAudience.objects.get_or_create(name='12+')
        TargetAudience.objects.get_or_create(name='6+')
        RoleType.objects.get_or_create(name='Главная')
        RoleType.objects.get_or_create(name='Второстепенная')
        role_type = RoleType.objects.get(name='Главная')
        premiere, _ = EventType.objects.get_or_create(
            name='Премьера',
            defaults={'price_multiplier': Decimal('1.50')},
        )
        EventType.objects.get_or_create(
            name='Обычный показ',
            defaults={'price_multiplier': Decimal('1.00')},
        )

        hall, _ = Hall.objects.get_or_create(name='Большой зал')
        if not hall.seats.exists():
            for row_num in range(1, 6):
                row, _ = Row.objects.get_or_create(number=row_num)
                for seat_num in range(1, 11):
                    seat, _ = Seat.objects.get_or_create(number=seat_num)
                    HallSeat.objects.get_or_create(hall=hall, row=row, seat=seat)

        Hall.objects.get_or_create(name='Малый зал')

        play, _ = Play.objects.get_or_create(
            title='Ревизор',
            defaults={
                'author': 'Н.В. Гоголь',
                'genre': genre,
                'audience': audience,
            },
        )
        role, _ = Role.objects.get_or_create(
            play=play,
            name='Хлестаков',
            defaults={'role_type': role_type},
        )

        for data in STAFF:
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'role': data['role'],
                    'email': f"{data['username']}@theater.local",
                },
            )
            user.role = data['role']
            user.is_active = True
            user.is_blocked = False
            if created or not user.has_usable_password():
                user.set_password(data['password'])
            user.save()

            employee, emp_created = Employee.objects.get_or_create(
                user=user,
                defaults={
                    'last_name': data['last_name'],
                    'first_name': data['first_name'],
                    'middle_name': data['middle_name'],
                    'gender': gender_f if data['username'] == 'director' else gender_m,
                    'rank': rank,
                    'category': category,
                    'voice': voice_soprano if data['username'] == 'director' else voice_baritone,
                    'birth_date': date(1985, 5, 15),
                    'height': 180,
                    'email': user.email,
                },
            )
            if not emp_created:
                employee.last_name = data['last_name']
                employee.first_name = data['first_name']
                employee.middle_name = data['middle_name']
                employee.save()

        actor = Employee.objects.get(user__username='actor')
        RoleAssignment.objects.get_or_create(role=role, employee=actor)

        perf_date = timezone.localdate() + timedelta(days=7)
        Performance.objects.get_or_create(
            play=play,
            hall=hall,
            date=perf_date,
            time=time(19, 0),
            defaults={
                'event_type': premiere,
                'base_price': Decimal('1500.00'),
            },
        )

        Employee.objects.filter(user__isnull=True).delete()

        self.stdout.write(self.style.SUCCESS('Demo data loaded.'))
        self.stdout.write('4 staff users (each with employee profile):')
        for data in STAFF:
            self.stdout.write(f"  {data['username']}/{data['password']} — {data['role']}")
