from django.conf import settings

from accounts.models import User


def system_info(request):
    nav = []
    if request.user.is_authenticated and not request.user.is_blocked:
        nav = [
            {'url': 'theater:dashboard', 'label': 'Главная'},
            {'url': 'theater:cabinet', 'label': 'Личный кабинет'},
        ]
        if request.user.role in (User.Role.ADMIN, User.Role.DIRECTOR, User.Role.CASHIER):
            nav.append({'url': 'theater:schedule', 'label': 'Расписание'})
        if request.user.role == User.Role.ADMIN:
            nav.extend(
                [
                    {'url': 'theater:staff_list', 'label': 'Сотрудники'},
                    {'url': 'theater:play_list', 'label': 'Репертуар'},
                    {'url': 'theater:performance_list', 'label': 'Сеансы'},
                    {'url': 'theater:hall_list', 'label': 'Залы'},
                    {'url': 'theater:genre_list', 'label': 'Жанры'},
                    {'url': 'theater:audience_list', 'label': 'Целевые аудитории'},
                    {'url': 'theater:rank_list', 'label': 'Звания'},
                    {'url': 'theater:voice_list', 'label': 'Голоса'},
                ]
            )
        if request.user.role in (User.Role.ADMIN, User.Role.DIRECTOR):
            nav.append({'url': 'theater:assignment_list', 'label': 'Назначение ролей'})
        if request.user.role in (User.Role.ADMIN, User.Role.CASHIER):
            nav.extend(
                [
                    {'url': 'theater:ticket_sale', 'label': 'Продажа билетов'},
                    {'url': 'theater:subscription_list', 'label': 'Абонементы'},
                ]
            )
        if request.user.role in (User.Role.ADMIN, User.Role.DIRECTOR):
            nav.append({'url': 'theater:reports', 'label': 'Отчёты'})

    return {
        'system_version': getattr(settings, 'SYSTEM_VERSION', '1.0.0'),
        'nav_items': nav,
        'current_user_role': getattr(request.user, 'role_label', ''),
    }
