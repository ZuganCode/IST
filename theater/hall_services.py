from django.db.models import Count, Max

from .models import Hall, HallSeat, Row, Seat, Ticket


class SeatInUseError(Exception):
    """Место нельзя удалить — есть проданные билеты."""


def hall_rows_with_counts(hall):
    return list(
        HallSeat.objects.filter(hall=hall)
        .values('row__number')
        .annotate(seat_count=Count('id'))
        .order_by('row__number')
    )


def get_next_row_number(hall):
    max_num = HallSeat.objects.filter(hall=hall).aggregate(m=Max('row__number'))['m']
    return (max_num or 0) + 1


def _seat_has_active_tickets(hall_seat):
    return Ticket.objects.filter(hall_seat=hall_seat, is_cancelled=False).exists()


def set_row_seat_count(hall, row_number, target_count):
    row, _ = Row.objects.get_or_create(number=row_number)
    existing = list(
        HallSeat.objects.filter(hall=hall, row=row)
        .select_related('seat')
        .order_by('seat__number')
    )
    current = len(existing)
    if target_count < 1:
        raise ValueError('В ряду должно быть хотя бы одно место.')

    if target_count > current:
        for n in range(current + 1, target_count + 1):
            seat, _ = Seat.objects.get_or_create(number=n)
            HallSeat.objects.get_or_create(hall=hall, row=row, seat=seat)
    elif target_count < current:
        for hall_seat in existing:
            if hall_seat.seat.number > target_count:
                if _seat_has_active_tickets(hall_seat):
                    raise SeatInUseError(
                        f'Нельзя убрать место {hall_seat.seat.number} в ряду {row_number}: '
                        'на него продан билет.'
                    )
                hall_seat.delete()


def add_hall_row(hall, seat_count):
    row_number = get_next_row_number(hall)
    set_row_seat_count(hall, row_number, seat_count)
    return row_number


def remove_hall_row(hall, row_number):
    seats = HallSeat.objects.filter(hall=hall, row__number=row_number)
    for hall_seat in seats:
        if _seat_has_active_tickets(hall_seat):
            raise SeatInUseError(
                f'Нельзя удалить ряд {row_number}: есть проданные билеты.'
            )
    deleted, _ = seats.delete()
    return deleted
