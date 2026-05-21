from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from .models import Employee, Performance, RoleAssignment, Ticket


def log_action(user, action, details=''):
    from .models import AuditLog

    AuditLog.objects.create(user=user, action=action, details=details)


def employee_has_schedule_conflict(employee, performance, exclude_assignment_id=None):
    """Проверка пересечения сеансов для сотрудника с активными назначениями."""
    window_start = timezone.make_aware(
        timezone.datetime.combine(performance.date, performance.time)
    )
    window_end = window_start + timedelta(hours=3)

    assignments = RoleAssignment.objects.filter(employee=employee).select_related(
        'role__play'
    )
    if exclude_assignment_id:
        assignments = assignments.exclude(pk=exclude_assignment_id)

    for assignment in assignments:
        for other in Performance.objects.filter(play=assignment.role.play):
            other_start = timezone.make_aware(
                timezone.datetime.combine(other.date, other.time)
            )
            other_end = other_start + timedelta(hours=3)
            if other_start < window_end and window_start < other_end:
                return True, other
    return False, None


def calculate_ticket_price(performance, subscription=None):
    price = performance.ticket_price
    if subscription and subscription.is_valid:
        discount = subscription.discount_percent / Decimal('100')
        price = (price * (Decimal('1') - discount)).quantize(Decimal('0.01'))
    return price


def performance_occupancy(performance):
    sold = Ticket.objects.filter(
        performance=performance,
        is_cancelled=False,
    ).count()
    total = performance.hall.seats.count()
    return sold, total


def actor_workload_report():
    return (
        RoleAssignment.objects.values(
            'employee__last_name',
            'employee__first_name',
            'employee__rank__name',
        )
        .annotate(roles_count=Count('id'))
        .order_by('-roles_count')
    )


def attendance_report(date_from=None, date_to=None):
    qs = Ticket.objects.filter(is_cancelled=False)
    if date_from:
        qs = qs.filter(performance__date__gte=date_from)
    if date_to:
        qs = qs.filter(performance__date__lte=date_to)
    return (
        qs.values('performance__play__title')
        .annotate(tickets=Count('id'))
        .order_by('-tickets')
    )


def sales_report(date_from=None, date_to=None):
    qs = Ticket.objects.filter(is_cancelled=False)
    if date_from:
        qs = qs.filter(sold_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(sold_at__date__lte=date_to)
    return qs.aggregate(total=Sum('price'), count=Count('id'))
