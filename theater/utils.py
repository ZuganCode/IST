def group_hall_seats_by_row(seats_queryset):
    """Группировка мест зала по рядам."""
    seats = list(seats_queryset.order_by('row__number', 'seat__number'))
    rows = []
    current_row = None
    current_seats = []
    for seat in seats:
        row_num = seat.row.number
        if current_row != row_num:
            if current_seats:
                rows.append({'number': current_row, 'seats': current_seats})
            current_row = row_num
            current_seats = [seat]
        else:
            current_seats.append(seat)
    if current_seats:
        rows.append({'number': current_row, 'seats': current_seats})
    return rows


def build_performance_seat_map(performance):
    """Схема зала: все места с статусом available/sold."""
    sold_ids = set(
        performance.tickets.filter(is_cancelled=False).values_list('hall_seat_id', flat=True)
    )
    all_seats = performance.hall.seats.select_related('row', 'seat').order_by(
        'row__number', 'seat__number'
    )
    rows = []
    current_row = None
    current_seats = []
    for hall_seat in all_seats:
        row_num = hall_seat.row.number
        seat_data = {
            'id': hall_seat.pk,
            'number': hall_seat.seat.number,
            'status': 'sold' if hall_seat.pk in sold_ids else 'available',
        }
        if current_row != row_num:
            if current_seats:
                rows.append({'number': current_row, 'seats': current_seats})
            current_row = row_num
            current_seats = [seat_data]
        else:
            current_seats.append(seat_data)
    if current_seats:
        rows.append({'number': current_row, 'seats': current_seats})
    return rows
