from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .models import User
from theater.services import log_action


@require_http_methods(['GET', 'POST'])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('theater:dashboard')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is None:
            error = 'Неверный логин или пароль.'
        elif user.is_blocked:
            error = 'Аккаунт заблокирован. Обратитесь к администратору.'
        else:
            login(request, user)
            log_action(user, 'login', user.username)
            return redirect('theater:dashboard')
    return render(request, 'accounts/login.html', {'error': error})


def logout_view(request):
    if request.user.is_authenticated:
        log_action(request.user, 'logout', request.user.username)
    logout(request)
    return redirect('accounts:login')
