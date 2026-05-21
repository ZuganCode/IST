from django.contrib import admin

from .models import (
    AuditLog,
    Category,
    City,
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
    RoleType,
    Row,
    Seat,
    Subscription,
    TargetAudience,
    Theater,
    Ticket,
    Tour,
    Voice,
)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'rank', 'category', 'voice', 'is_active')
    search_fields = ('last_name', 'first_name', 'middle_name')
    list_filter = ('rank', 'category', 'gender', 'voice')


admin.site.register([
    City,
    Theater,
    Gender,
    Rank,
    Category,
    Voice,
    Genre,
    TargetAudience,
    Play,
    RoleType,
    Role,
    RoleAssignment,
    EventType,
    Hall,
    Row,
    Seat,
    HallSeat,
    Performance,
    Customer,
    Subscription,
    Ticket,
    Tour,
    AuditLog,
])
