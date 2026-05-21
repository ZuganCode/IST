from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from accounts.models import User


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.is_blocked:
                messages.error(request, 'Ваш аккаунт заблокирован.')
                return redirect('accounts:login')
            if request.user.role not in roles and not request.user.is_superuser:
                messages.error(request, 'Недостаточно прав для выполнения действия.')
                return redirect('theater:dashboard')
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


ADMIN = role_required(User.Role.ADMIN)
DIRECTOR = role_required(User.Role.ADMIN, User.Role.DIRECTOR)
CASHIER = role_required(User.Role.ADMIN, User.Role.CASHIER)
STAFF = role_required(
    User.Role.ADMIN,
    User.Role.DIRECTOR,
    User.Role.CASHIER,
    User.Role.EMPLOYEE,
)
