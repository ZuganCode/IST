from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction

from accounts.models import User

from .models import (
    Category,
    Customer,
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
    Row,
    Seat,
    Subscription,
    TargetAudience,
    Voice,
)

UserModel = get_user_model()


class StaffAccountForm(forms.Form):
    """Единая форма: учётная запись + кадровый профиль сотрудника."""

    username = forms.CharField(max_length=150, label='Логин')
    email = forms.EmailField(required=False, label='Email')
    role = forms.ChoiceField(choices=User.Role.choices, label='Роль в системе')
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Пароль',
        help_text='При создании обязателен. При редактировании оставьте пустым, чтобы не менять.',
    )
    is_blocked = forms.BooleanField(required=False, label='Заблокирован')
    is_active = forms.BooleanField(required=False, initial=True, label='Активен')

    last_name = forms.CharField(max_length=100, label='Фамилия')
    first_name = forms.CharField(max_length=100, label='Имя')
    middle_name = forms.CharField(max_length=100, required=False, label='Отчество')
    gender = forms.ModelChoiceField(queryset=Gender.objects.all(), label='Пол')
    rank = forms.ModelChoiceField(queryset=Rank.objects.all(), label='Звание')
    category = forms.ModelChoiceField(queryset=Category.objects.all(), label='Категория')
    voice = forms.ModelChoiceField(queryset=Voice.objects.all(), label='Голос')
    birth_date = forms.DateField(
        label='Дата рождения',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        input_formats=['%Y-%m-%d'],
    )
    height = forms.IntegerField(required=False, label='Рост (см)')
    phone = forms.CharField(max_length=30, required=False, label='Телефон')

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_instance = user
        if not args and user:
            self.fields['is_active'].initial = user.is_active
        if user:
            employee = getattr(user, 'employee_profile', None)
            self.fields['password'].required = False
            self.fields['password'].help_text = 'Оставьте пустым, чтобы не менять пароль.'
            self.initial.update(
                {
                    'username': user.username,
                    'email': user.email,
                    'role': user.role,
                    'is_blocked': user.is_blocked,
                    'is_active': user.is_active,
                }
            )
            if employee:
                self.initial.update(
                    {
                        'last_name': employee.last_name,
                        'first_name': employee.first_name,
                        'middle_name': employee.middle_name,
                        'gender': employee.gender_id,
                        'rank': employee.rank_id,
                        'category': employee.category_id,
                        'voice': employee.voice_id,
                        'birth_date': employee.birth_date.isoformat() if employee.birth_date else None,
                        'height': employee.height,
                        'phone': employee.phone,
                    }
                )
        else:
            self.fields['password'].required = True

    def clean_username(self):
        username = self.cleaned_data['username']
        qs = UserModel.objects.filter(username=username)
        if self.user_instance:
            qs = qs.exclude(pk=self.user_instance.pk)
        if qs.exists():
            raise forms.ValidationError('Пользователь с таким логином уже существует.')
        return username

    def clean(self):
        cleaned = super().clean()
        if not self.user_instance and not cleaned.get('password'):
            self.add_error('password', 'Укажите пароль для нового сотрудника.')
        return cleaned

    @transaction.atomic
    def save(self):
        data = self.cleaned_data
        if self.user_instance:
            user = self.user_instance
            user.username = data['username']
            user.email = data['email']
            user.role = data['role']
            user.is_blocked = data['is_blocked']
            user.is_active = data['is_active']
            if data.get('password'):
                user.set_password(data['password'])
            user.save()
            employee = user.employee_profile
        else:
            user = UserModel(
                username=data['username'],
                email=data['email'],
                role=data['role'],
                is_blocked=data['is_blocked'],
                is_active=data['is_active'],
            )
            user.set_password(data['password'])
            user.save()
            employee = Employee(user=user)

        employee.last_name = data['last_name']
        employee.first_name = data['first_name']
        employee.middle_name = data.get('middle_name', '')
        employee.gender = data['gender']
        employee.rank = data['rank']
        employee.category = data['category']
        employee.voice = data['voice']
        employee.birth_date = data['birth_date']
        employee.height = data.get('height')
        employee.phone = data.get('phone', '')
        employee.email = data.get('email', '')
        employee.is_active = data['is_active']
        employee.save()
        return user


class GenreForm(forms.ModelForm):
    class Meta:
        model = Genre
        fields = ['name']


class RankForm(forms.ModelForm):
    class Meta:
        model = Rank
        fields = ['name']


class VoiceForm(forms.ModelForm):
    class Meta:
        model = Voice
        fields = ['name']


class TargetAudienceForm(forms.ModelForm):
    class Meta:
        model = TargetAudience
        fields = ['name']


class HallCreateForm(forms.ModelForm):
    row_count = forms.IntegerField(min_value=1, max_value=50, initial=5, label='Количество рядов')
    seats_per_row = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=10,
        label='Мест в каждом ряду',
    )

    class Meta:
        model = Hall
        fields = ['name']

    def save(self, commit=True):
        hall = super().save(commit=commit)
        if commit:
            from .hall_services import set_row_seat_count

            for row_num in range(1, self.cleaned_data['row_count'] + 1):
                set_row_seat_count(hall, row_num, self.cleaned_data['seats_per_row'])
        return hall


class HallEditForm(forms.ModelForm):
    class Meta:
        model = Hall
        fields = ['name']


class HallLayoutForm(forms.Form):
    """Динамическая форма: количество мест в каждом ряду."""

    add_row_seats = forms.IntegerField(
        min_value=1,
        max_value=50,
        required=False,
        label='Мест в новом ряду',
        help_text='Оставьте пустым, если не добавляете ряд.',
    )

    def __init__(self, hall, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.hall = hall
        from .hall_services import hall_rows_with_counts

        for row in hall_rows_with_counts(hall):
            num = row['row__number']
            self.fields[f'row_{num}_seats'] = forms.IntegerField(
                min_value=1,
                max_value=50,
                initial=row['seat_count'],
                label=f'Ряд {num}',
            )


class PlayForm(forms.ModelForm):
    class Meta:
        model = Play
        fields = ['title', 'author', 'genre', 'audience', 'description', 'is_active']


class RoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = ['name', 'role_type', 'is_understudy']


class PerformanceForm(forms.ModelForm):
    class Meta:
        model = Performance
        fields = ['play', 'hall', 'event_type', 'date', 'time', 'base_price']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
        }


class RoleAssignmentForm(forms.ModelForm):
    class Meta:
        model = RoleAssignment
        fields = ['role', 'employee', 'assigned_at', 'notes']
        widgets = {'assigned_at': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *args, play=None, **kwargs):
        super().__init__(*args, **kwargs)
        if play:
            self.fields['role'].queryset = Role.objects.filter(play=play)
        self.fields['employee'].queryset = Employee.objects.filter(
            is_active=True
        ).select_related('user')


class TicketSaleForm(forms.Form):
    performance = forms.ModelChoiceField(
        queryset=Performance.objects.select_related('play', 'hall'),
        label='Сеанс',
    )
    hall_seat = forms.ModelChoiceField(
        queryset=HallSeat.objects.none(),
        label='Место',
    )
    customer_last_name = forms.CharField(max_length=100, required=False, label='Фамилия покупателя')
    customer_first_name = forms.CharField(max_length=100, required=False, label='Имя покупателя')
    subscription = forms.ModelChoiceField(
        queryset=Subscription.objects.none(),
        required=False,
        label='Абонемент',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.utils import timezone

        self.fields['subscription'].queryset = Subscription.objects.filter(
            expires_at__gte=timezone.localdate()
        )


class SubscriptionForm(forms.ModelForm):
    customer_last_name = forms.CharField(max_length=100, label='Фамилия')
    customer_first_name = forms.CharField(max_length=100, label='Имя')
    customer_middle_name = forms.CharField(max_length=100, required=False, label='Отчество')

    class Meta:
        model = Subscription
        fields = ['issued_at', 'expires_at', 'discount_percent']
        widgets = {
            'issued_at': forms.DateInput(attrs={'type': 'date'}),
            'expires_at': forms.DateInput(attrs={'type': 'date'}),
        }


class ReportFilterForm(forms.Form):
    date_from = forms.DateField(required=False, label='С', widget=forms.DateInput(attrs={'type': 'date'}))
    date_to = forms.DateField(required=False, label='По', widget=forms.DateInput(attrs={'type': 'date'}))
    play = forms.ModelChoiceField(
        queryset=Play.objects.all(),
        required=False,
        label='Спектакль',
    )
