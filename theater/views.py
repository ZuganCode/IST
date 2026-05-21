from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from accounts.models import User

from .decorators import ADMIN, CASHIER, DIRECTOR, STAFF, role_required
from .forms import (
    GenreForm,
    HallCreateForm,
    HallEditForm,
    HallLayoutForm,
    PerformanceForm,
    PlayForm,
    RankForm,
    ReportFilterForm,
    RoleAssignmentForm,
    RoleForm,
    StaffAccountForm,
    SubscriptionForm,
    TargetAudienceForm,
    TicketSaleForm,
    VoiceForm,
)
from .models import Genre, Hall, Rank, Role, TargetAudience, Voice
from .hall_services import SeatInUseError, add_hall_row, hall_rows_with_counts, remove_hall_row, set_row_seat_count
from .utils import build_performance_seat_map
from .models import (
    Customer,
    Employee,
    HallSeat,
    Performance,
    Play,
    RoleAssignment,
    Subscription,
    Ticket,
)
from . import pdf_reports
from .services import (
    calculate_ticket_price,
    employee_has_schedule_conflict,
    log_action,
    performance_occupancy,
)


@STAFF
def dashboard(request):
    context = {'today': timezone.localdate()}
    if request.user.role == User.Role.CASHIER:
        context['shift_sales'] = Ticket.objects.filter(
            sold_by=request.user,
            sold_at__date=timezone.localdate(),
            is_cancelled=False,
        ).count()
    return render(request, 'theater/dashboard.html', context)


@STAFF
def cabinet(request):
    employee = request.user.employee
    assignments = []
    tours = []
    if employee:
        assignments = RoleAssignment.objects.filter(employee=employee).select_related(
            'role__play'
        )
        tours = employee.tours.all()
    return render(
        request,
        'theater/cabinet.html',
        {'employee': employee, 'assignments': assignments, 'tours': tours},
    )


@STAFF
def schedule(request):
    performances = Performance.objects.select_related('play', 'hall', 'event_type')
    return render(request, 'theater/schedule.html', {'performances': performances})


# --- Сотрудники (учётные записи) ---


@ADMIN
def staff_list(request):
    qs = User.objects.select_related(
        'employee_profile',
        'employee_profile__rank',
        'employee_profile__category',
    ).order_by('username')
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(employee_profile__last_name__icontains=q)
            | Q(employee_profile__first_name__icontains=q)
        )
    role = request.GET.get('role')
    if role:
        qs = qs.filter(role=role)
    return render(request, 'theater/staff_list.html', {'staff_users': qs, 'q': q, 'roles': User.Role})


@ADMIN
@require_http_methods(['GET', 'POST'])
def staff_create(request):
    form = StaffAccountForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        log_action(request.user, 'create_staff', user.username)
        messages.success(request, f'Сотрудник {user.employee.full_name} добавлен.')
        return redirect('theater:staff_list')
    return render(request, 'theater/staff_form.html', {'form': form, 'title': 'Новый сотрудник'})


@ADMIN
@require_http_methods(['GET', 'POST'])
def staff_edit(request, pk):
    user = get_object_or_404(User.objects.select_related('employee_profile'), pk=pk)
    if not hasattr(user, 'employee_profile'):
        messages.error(request, 'У пользователя нет кадрового профиля. Создайте запись заново.')
        return redirect('theater:staff_list')
    if request.method == 'POST':
        form = StaffAccountForm(request.POST, user=user)
        if form.is_valid():
            form.save()
            log_action(request.user, 'update_staff', user.username)
            messages.success(request, 'Данные сотрудника обновлены.')
            return redirect('theater:staff_list')
    else:
        form = StaffAccountForm(user=user)
    return render(
        request,
        'theater/staff_form.html',
        {'form': form, 'title': f'Редактирование: {user.employee.full_name}'},
    )


@ADMIN
@require_http_methods(['POST'])
def staff_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, 'Нельзя удалить свою учётную запись.')
        return redirect('theater:staff_list')
    employee = getattr(user, 'employee_profile', None)
    if employee and RoleAssignment.objects.filter(employee=employee).exists():
        messages.error(request, 'Нельзя удалить сотрудника с активными назначениями ролей.')
        return redirect('theater:staff_list')
    name = employee.full_name if employee else user.username
    user.delete()
    log_action(request.user, 'delete_staff', name)
    messages.success(request, 'Сотрудник удалён.')
    return redirect('theater:staff_list')


# --- Справочники: жанры, аудитории, залы ---


@ADMIN
def genre_list(request):
    return render(request, 'theater/genre_list.html', {'items': Genre.objects.order_by('name')})


@ADMIN
@require_http_methods(['GET', 'POST'])
def genre_create(request):
    form = GenreForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Жанр добавлен.')
        return redirect('theater:genre_list')
    return render(request, 'theater/reference_form.html', {'form': form, 'title': 'Новый жанр'})


@ADMIN
@require_http_methods(['GET', 'POST'])
def genre_edit(request, pk):
    item = get_object_or_404(Genre, pk=pk)
    form = GenreForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Жанр обновлён.')
        return redirect('theater:genre_list')
    return render(request, 'theater/reference_form.html', {'form': form, 'title': 'Редактирование жанра'})


@ADMIN
@require_http_methods(['POST'])
def genre_delete(request, pk):
    item = get_object_or_404(Genre, pk=pk)
    if Play.objects.filter(genre=item).exists():
        messages.error(request, 'Жанр используется в репертуаре.')
        return redirect('theater:genre_list')
    item.delete()
    messages.success(request, 'Жанр удалён.')
    return redirect('theater:genre_list')


@ADMIN
def audience_list(request):
    return render(
        request,
        'theater/audience_list.html',
        {'items': TargetAudience.objects.order_by('name')},
    )


@ADMIN
@require_http_methods(['GET', 'POST'])
def audience_create(request):
    form = TargetAudienceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Целевая аудитория добавлена.')
        return redirect('theater:audience_list')
    return render(
        request,
        'theater/reference_form.html',
        {'form': form, 'title': 'Новая целевая аудитория'},
    )


@ADMIN
@require_http_methods(['GET', 'POST'])
def audience_edit(request, pk):
    item = get_object_or_404(TargetAudience, pk=pk)
    form = TargetAudienceForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Целевая аудитория обновлена.')
        return redirect('theater:audience_list')
    return render(
        request,
        'theater/reference_form.html',
        {'form': form, 'title': 'Редактирование аудитории'},
    )


@ADMIN
@require_http_methods(['POST'])
def audience_delete(request, pk):
    item = get_object_or_404(TargetAudience, pk=pk)
    if Play.objects.filter(audience=item).exists():
        messages.error(request, 'Аудитория используется в репертуаре.')
        return redirect('theater:audience_list')
    item.delete()
    messages.success(request, 'Целевая аудитория удалена.')
    return redirect('theater:audience_list')


@ADMIN
def rank_list(request):
    return render(request, 'theater/rank_list.html', {'items': Rank.objects.order_by('name')})


@ADMIN
@require_http_methods(['GET', 'POST'])
def rank_create(request):
    form = RankForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Звание добавлено.')
        return redirect('theater:rank_list')
    return render(request, 'theater/reference_form.html', {'form': form, 'title': 'Новое звание'})


@ADMIN
@require_http_methods(['GET', 'POST'])
def rank_edit(request, pk):
    item = get_object_or_404(Rank, pk=pk)
    form = RankForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Звание обновлено.')
        return redirect('theater:rank_list')
    return render(request, 'theater/reference_form.html', {'form': form, 'title': 'Редактирование звания'})


@ADMIN
@require_http_methods(['POST'])
def rank_delete(request, pk):
    item = get_object_or_404(Rank, pk=pk)
    if Employee.objects.filter(rank=item).exists():
        messages.error(request, 'Звание назначено сотрудникам.')
        return redirect('theater:rank_list')
    item.delete()
    messages.success(request, 'Звание удалено.')
    return redirect('theater:rank_list')


@ADMIN
def voice_list(request):
    return render(request, 'theater/voice_list.html', {'items': Voice.objects.order_by('name')})


@ADMIN
@require_http_methods(['GET', 'POST'])
def voice_create(request):
    form = VoiceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Голос добавлен.')
        return redirect('theater:voice_list')
    return render(request, 'theater/reference_form.html', {'form': form, 'title': 'Новый тип голоса'})


@ADMIN
@require_http_methods(['GET', 'POST'])
def voice_edit(request, pk):
    item = get_object_or_404(Voice, pk=pk)
    form = VoiceForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Голос обновлён.')
        return redirect('theater:voice_list')
    return render(request, 'theater/reference_form.html', {'form': form, 'title': 'Редактирование голоса'})


@ADMIN
@require_http_methods(['POST'])
def voice_delete(request, pk):
    item = get_object_or_404(Voice, pk=pk)
    if Employee.objects.filter(voice=item).exists():
        messages.error(request, 'Голос назначен сотрудникам.')
        return redirect('theater:voice_list')
    item.delete()
    messages.success(request, 'Голос удалён.')
    return redirect('theater:voice_list')


@ADMIN
def hall_list(request):
    halls = Hall.objects.prefetch_related('seats').order_by('name')
    for hall in halls:
        hall.seat_count = hall.seats.count()
        hall.rows_info = hall_rows_with_counts(hall)
    return render(request, 'theater/hall_list.html', {'halls': halls})


@ADMIN
@require_http_methods(['GET', 'POST'])
def hall_create(request):
    form = HallCreateForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        hall = form.save()
        log_action(request.user, 'create_hall', hall.name)
        messages.success(request, f'Зал «{hall.name}» создан.')
        return redirect('theater:hall_edit', pk=hall.pk)
    return render(request, 'theater/hall_form.html', {'form': form, 'title': 'Новый зал'})


@ADMIN
@require_http_methods(['GET', 'POST'])
def hall_edit(request, pk):
    hall = get_object_or_404(Hall, pk=pk)
    name_form = HallEditForm(
        request.POST if request.method == 'POST' and 'save_hall' in request.POST else None,
        instance=hall,
    )
    layout_form = HallLayoutForm(
        hall,
        request.POST if request.method == 'POST' and 'save_layout' in request.POST else None,
    )

    if request.method == 'POST' and 'save_hall' in request.POST and name_form.is_valid():
        name_form.save()
        log_action(request.user, 'update_hall', hall.name)
        messages.success(request, 'Сведения о зале сохранены.')
        return redirect('theater:hall_edit', pk=hall.pk)

    if request.method == 'POST' and 'save_layout' in request.POST and layout_form.is_valid():
        try:
            for key, value in layout_form.cleaned_data.items():
                if key.startswith('row_') and key.endswith('_seats'):
                    row_num = int(key.replace('row_', '').replace('_seats', ''))
                    set_row_seat_count(hall, row_num, value)
            new_seats = layout_form.cleaned_data.get('add_row_seats')
            if new_seats:
                row_num = add_hall_row(hall, new_seats)
                messages.success(request, f'Добавлен ряд {row_num} ({new_seats} мест).')
            else:
                messages.success(request, 'Схема мест обновлена.')
            log_action(request.user, 'update_hall_layout', hall.name)
            return redirect('theater:hall_edit', pk=hall.pk)
        except SeatInUseError as exc:
            messages.error(request, str(exc))

    rows = hall_rows_with_counts(hall)
    row_fields = [
        {
            'number': row['row__number'],
            'field': layout_form[f"row_{row['row__number']}_seats"],
        }
        for row in rows
    ]
    return render(
        request,
        'theater/hall_edit.html',
        {
            'hall': hall,
            'name_form': name_form,
            'layout_form': layout_form,
            'row_fields': row_fields,
            'total_seats': hall.seats.count(),
        },
    )


@ADMIN
@require_http_methods(['POST'])
def hall_row_delete(request, pk, row_number):
    hall = get_object_or_404(Hall, pk=pk)
    try:
        remove_hall_row(hall, row_number)
        messages.success(request, f'Ряд {row_number} удалён.')
        log_action(request.user, 'delete_hall_row', f'{hall.name}, ряд {row_number}')
    except SeatInUseError as exc:
        messages.error(request, str(exc))
    return redirect('theater:hall_edit', pk=hall.pk)


@ADMIN
@require_http_methods(['POST'])
def hall_delete(request, pk):
    hall = get_object_or_404(Hall, pk=pk)
    if Performance.objects.filter(hall=hall).exists():
        messages.error(request, 'Нельзя удалить зал с запланированными сеансами.')
        return redirect('theater:hall_list')
    name = hall.name
    hall.delete()
    log_action(request.user, 'delete_hall', name)
    messages.success(request, 'Зал удалён.')
    return redirect('theater:hall_list')


# --- Репертуар ---


@ADMIN
def play_list(request):
    qs = Play.objects.select_related('genre', 'audience')
    genre = request.GET.get('genre')
    q = request.GET.get('q', '').strip()
    if genre:
        qs = qs.filter(genre_id=genre)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(author__icontains=q))
    return render(request, 'theater/play_list.html', {'plays': qs, 'q': q})


@ADMIN
@require_http_methods(['GET', 'POST'])
def play_create(request):
    form = PlayForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        play = form.save()
        log_action(request.user, 'create_play', play.title)
        messages.success(request, 'Спектакль добавлен. Добавьте роли в спектакле.')
        return redirect('theater:play_edit', pk=play.pk)
    return render(request, 'theater/play_form.html', {'form': form, 'title': 'Новый спектакль', 'play': None})


@ADMIN
@require_http_methods(['GET', 'POST'])
def play_edit(request, pk):
    play = get_object_or_404(Play, pk=pk)
    form = PlayForm(request.POST if request.method == 'POST' else None, instance=play)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Спектакль обновлён.')
        return redirect('theater:play_edit', pk=play.pk)
    roles = play.roles.select_related('role_type').prefetch_related('assignments')
    return render(
        request,
        'theater/play_form.html',
        {
            'form': form,
            'play': play,
            'roles': roles,
            'title': f'Редактирование: {play.title}',
        },
    )


@role_required(User.Role.ADMIN, User.Role.DIRECTOR)
@require_http_methods(['GET', 'POST'])
def play_role_create(request, play_pk):
    play = get_object_or_404(Play, pk=play_pk)
    form = RoleForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        role = form.save(commit=False)
        role.play = play
        role.save()
        messages.success(request, f'Роль «{role.name}» добавлена.')
        if request.POST.get('next') == 'assignments':
            return redirect(f"{reverse('theater:assignment_list')}?play={play.pk}")
        return redirect('theater:play_edit', pk=play.pk)
    return render(
        request,
        'theater/role_form.html',
        {
            'form': form,
            'play': play,
            'title': f'Новая роль — {play.title}',
            'next': request.GET.get('next', ''),
        },
    )


@role_required(User.Role.ADMIN, User.Role.DIRECTOR)
@require_http_methods(['GET', 'POST'])
def play_role_edit(request, play_pk, pk):
    play = get_object_or_404(Play, pk=play_pk)
    role = get_object_or_404(Role, pk=pk, play=play)
    form = RoleForm(request.POST if request.method == 'POST' else None, instance=role)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Роль обновлена.')
        if request.POST.get('next') == 'assignments':
            return redirect(f"{reverse('theater:assignment_list')}?play={play.pk}")
        return redirect('theater:play_edit', pk=play.pk)
    return render(
        request,
        'theater/role_form.html',
        {
            'form': form,
            'play': play,
            'title': f'Редактирование роли — {play.title}',
            'next': request.GET.get('next', ''),
        },
    )


@role_required(User.Role.ADMIN, User.Role.DIRECTOR)
@require_http_methods(['POST'])
def play_role_delete(request, play_pk, pk):
    play = get_object_or_404(Play, pk=play_pk)
    role = get_object_or_404(Role, pk=pk, play=play)
    if RoleAssignment.objects.filter(role=role).exists():
        messages.error(request, 'Нельзя удалить роль с назначенными исполнителями.')
    else:
        name = role.name
        role.delete()
        messages.success(request, f'Роль «{name}» удалена.')
    referer = request.META.get('HTTP_REFERER', '')
    if 'assignments' in referer:
        return redirect(f"{reverse('theater:assignment_list')}?play={play.pk}")
    return redirect('theater:play_edit', pk=play.pk)


@ADMIN
@require_http_methods(['POST'])
def play_delete(request, pk):
    play = get_object_or_404(Play, pk=pk)
    if Ticket.objects.filter(performance__play=play, is_cancelled=False).exists():
        messages.error(request, 'Нельзя удалить спектакль с проданными билетами.')
        return redirect('theater:play_list')
    title = play.title
    play.delete()
    log_action(request.user, 'delete_play', title)
    messages.success(request, 'Спектакль удалён.')
    return redirect('theater:play_list')


@ADMIN
def performance_list(request):
    performances = Performance.objects.select_related('play', 'hall', 'event_type')
    return render(request, 'theater/performance_list.html', {'performances': performances})


@ADMIN
@require_http_methods(['GET', 'POST'])
def performance_create(request):
    form = PerformanceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        performance = form.save()
        log_action(request.user, 'create_performance', str(performance))
        messages.success(request, 'Сеанс создан.')
        return redirect('theater:performance_list')
    return render(request, 'theater/performance_form.html', {'form': form, 'title': 'Новый сеанс'})


# --- Назначение ролей ---


@DIRECTOR
def assignment_list(request):
    assignments = RoleAssignment.objects.select_related(
        'role__play', 'employee', 'employee__rank'
    )
    play_id = request.GET.get('play')
    play = None
    roles = []
    if play_id:
        play = Play.objects.filter(pk=play_id).first()
        if play:
            assignments = assignments.filter(role__play_id=play_id)
            roles = play.roles.select_related('role_type')
    plays = Play.objects.filter(is_active=True)
    return render(
        request,
        'theater/assignment_list.html',
        {'assignments': assignments, 'play': play, 'roles': roles, 'plays': plays},
    )


@DIRECTOR
@require_http_methods(['GET', 'POST'])
def assignment_create(request):
    play_id = request.GET.get('play') or request.POST.get('play')
    if not play_id and request.method == 'GET':
        plays = Play.objects.filter(is_active=True)
        return render(request, 'theater/assignment_select_play.html', {'plays': plays})
    play = get_object_or_404(Play, pk=play_id) if play_id else None
    form = RoleAssignmentForm(request.POST or None, play=play)
    if request.method == 'POST' and form.is_valid():
        assignment = form.save(commit=False)
        conflict, other = employee_has_schedule_conflict(
            assignment.employee,
            Performance.objects.filter(play=assignment.role.play).first(),
        )
        if conflict and other:
            messages.warning(
                request,
                f'Возможен конфликт расписания с сеансом {other}. Назначение сохранено.',
            )
        assignment.save()
        log_action(
            request.user,
            'assign_role',
            f'{assignment.employee} — {assignment.role}',
        )
        messages.success(request, 'Роль назначена.')
        return redirect('theater:assignment_list')
    return render(
        request,
        'theater/assignment_form.html',
        {'form': form, 'play': play, 'title': 'Назначение роли'},
    )


# --- Продажа билетов ---


@CASHIER
@require_http_methods(['GET', 'POST'])
def ticket_sale(request):
    selected_performance = None
    seat_map = []
    perf_id = request.GET.get('performance') or request.POST.get('performance')

    if request.method == 'POST' and perf_id:
        seat_ids = request.POST.getlist('hall_seat')
        if seat_ids:
            performance = get_object_or_404(Performance, pk=perf_id)
            subscription = None
            sub_id = request.POST.get('subscription')
            if sub_id:
                subscription = Subscription.objects.filter(pk=sub_id).first()
            customer = None
            ln = request.POST.get('customer_last_name', '').strip()
            fn = request.POST.get('customer_first_name', '').strip()
            if ln and fn:
                customer, _ = Customer.objects.get_or_create(last_name=ln, first_name=fn)

            sold_ids = set(
                performance.tickets.filter(is_cancelled=False).values_list(
                    'hall_seat_id', flat=True
                )
            )
            seat_pks = [int(s) for s in seat_ids]
            if any(pk in sold_ids for pk in seat_pks):
                messages.error(request, 'Одно или несколько мест уже заняты.')
            else:
                created = []
                with transaction.atomic():
                    for seat_pk in seat_pks:
                        hall_seat = get_object_or_404(
                            HallSeat,
                            pk=seat_pk,
                            hall=performance.hall,
                        )
                        price = calculate_ticket_price(performance, subscription)
                        ticket = Ticket.objects.create(
                            performance=performance,
                            hall_seat=hall_seat,
                            customer=customer,
                            subscription=subscription,
                            sold_by=request.user,
                            price=price,
                        )
                        created.append(ticket)
                if created:
                    log_action(request.user, 'sell_ticket', f'{len(created)} билет(ов)')
                    messages.success(request, f'Продано билетов: {len(created)}.')
                    ticket_ids = ','.join(str(t.pk) for t in created)
                    return redirect(
                        f"{reverse('theater:ticket_sale_success')}?ids={ticket_ids}"
                    )

    form = TicketSaleForm()
    if perf_id:
        selected_performance = get_object_or_404(
            Performance.objects.select_related('play', 'hall', 'event_type'),
            pk=perf_id,
        )
        seat_map = build_performance_seat_map(selected_performance)
    return render(
        request,
        'theater/ticket_sale.html',
        {
            'form': form,
            'selected_performance': selected_performance,
            'seat_map': seat_map,
        },
    )


@CASHIER
def ticket_sale_success(request):
    raw = request.GET.get('ids', '')
    ids = [int(x) for x in raw.split(',') if x.strip().isdigit()]
    tickets = (
        Ticket.objects.filter(pk__in=ids)
        .select_related('performance__play', 'performance__hall', 'hall_seat__row', 'hall_seat__seat')
        .order_by('pk')
    )
    if not tickets:
        messages.info(request, 'Билеты не найдены.')
        return redirect('theater:ticket_sale')
    total = sum(t.price for t in tickets)
    return render(
        request,
        'theater/ticket_sale_success.html',
        {'tickets': tickets, 'total': total},
    )


@CASHIER
@require_GET
def ticket_pdf(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    if request.user.role == User.Role.CASHIER and ticket.sold_by != request.user:
        raise Http404
    buffer = pdf_reports.ticket_pdf(ticket)
    return FileResponse(buffer, as_attachment=True, filename=f'ticket_{pk}.pdf')


@CASHIER
@require_GET
def tickets_pdf_all(request):
    """Скачать все билеты одним ZIP-архивом."""
    import zipfile
    from io import BytesIO

    raw = request.GET.get('ids', '')
    ids = [int(x) for x in raw.split(',') if x.strip().isdigit()]
    tickets = Ticket.objects.filter(pk__in=ids).select_related(
        'performance__play', 'hall_seat__row', 'hall_seat__seat'
    )
    if not tickets:
        raise Http404
    if request.user.role == User.Role.CASHIER:
        tickets = tickets.filter(sold_by=request.user)
    if not tickets.exists():
        raise Http404

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for ticket in tickets:
            pdf_data = pdf_reports.ticket_pdf(ticket).read()
            zf.writestr(f'bilet_{ticket.pk}.pdf', pdf_data)
    buffer.seek(0)
    return FileResponse(
        buffer,
        as_attachment=True,
        filename='bilety.zip',
        content_type='application/zip',
    )


@ADMIN
@require_http_methods(['POST'])
def ticket_cancel(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    ticket.is_cancelled = True
    ticket.save(update_fields=['is_cancelled'])
    log_action(request.user, 'cancel_ticket', f'Билет #{pk}')
    messages.success(request, 'Продажа билета отменена.')
    return redirect('theater:ticket_sale')


# --- Абонементы ---


@CASHIER
def subscription_list(request):
    subscriptions = Subscription.objects.select_related('customer')
    return render(request, 'theater/subscription_list.html', {'subscriptions': subscriptions})


@CASHIER
@require_http_methods(['GET', 'POST'])
def subscription_create(request):
    form = SubscriptionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = Customer.objects.create(
            last_name=form.cleaned_data['customer_last_name'],
            first_name=form.cleaned_data['customer_first_name'],
            middle_name=form.cleaned_data.get('customer_middle_name', ''),
        )
        subscription = form.save(commit=False)
        subscription.customer = customer
        subscription.save()
        messages.success(request, 'Абонемент оформлен.')
        return redirect('theater:subscription_list')
    return render(
        request,
        'theater/subscription_form.html',
        {'form': form, 'title': 'Новый абонемент'},
    )


# --- Отчёты ---


@DIRECTOR
def reports(request):
    form = ReportFilterForm(request.GET or None)
    return render(request, 'theater/reports.html', {'form': form})


@DIRECTOR
@require_GET
def report_download(request, report_type):
    form = ReportFilterForm(request.GET)
    date_from = form.data.get('date_from') or None
    date_to = form.data.get('date_to') or None
    play_id = form.data.get('play')

    builders = {
        'schedule': lambda: pdf_reports.schedule_pdf(date_from, date_to),
        'workload': lambda: pdf_reports.workload_pdf(),
        'attendance': lambda: pdf_reports.attendance_pdf(date_from, date_to),
        'sales': lambda: pdf_reports.sales_pdf(date_from, date_to),
        'cast': lambda: pdf_reports.cast_pdf(play_id) if play_id else None,
    }
    builder = builders.get(report_type)
    if not builder:
        raise Http404
    buffer = builder()
    if buffer is None:
        messages.error(request, 'Выберите спектакль для отчёта по исполнителям.')
        return redirect('theater:reports')
    return FileResponse(buffer, as_attachment=True, filename=f'{report_type}.pdf')

