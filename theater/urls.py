from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = 'theater'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('cabinet/', views.cabinet, name='cabinet'),
    path('schedule/', views.schedule, name='schedule'),
    # Сотрудники = пользователи с кадровым профилем
    path('staff/', views.staff_list, name='staff_list'),
    path('staff/new/', views.staff_create, name='staff_create'),
    path('staff/<int:pk>/edit/', views.staff_edit, name='staff_edit'),
    path('staff/<int:pk>/delete/', views.staff_delete, name='staff_delete'),
    path('employees/', RedirectView.as_view(pattern_name='theater:staff_list', permanent=True)),
    path('users/', RedirectView.as_view(pattern_name='theater:staff_list', permanent=True)),
    # Справочники
    path('genres/', views.genre_list, name='genre_list'),
    path('genres/new/', views.genre_create, name='genre_create'),
    path('genres/<int:pk>/edit/', views.genre_edit, name='genre_edit'),
    path('genres/<int:pk>/delete/', views.genre_delete, name='genre_delete'),
    path('audiences/', views.audience_list, name='audience_list'),
    path('audiences/new/', views.audience_create, name='audience_create'),
    path('audiences/<int:pk>/edit/', views.audience_edit, name='audience_edit'),
    path('audiences/<int:pk>/delete/', views.audience_delete, name='audience_delete'),
    path('ranks/', views.rank_list, name='rank_list'),
    path('ranks/new/', views.rank_create, name='rank_create'),
    path('ranks/<int:pk>/edit/', views.rank_edit, name='rank_edit'),
    path('ranks/<int:pk>/delete/', views.rank_delete, name='rank_delete'),
    path('voices/', views.voice_list, name='voice_list'),
    path('voices/new/', views.voice_create, name='voice_create'),
    path('voices/<int:pk>/edit/', views.voice_edit, name='voice_edit'),
    path('voices/<int:pk>/delete/', views.voice_delete, name='voice_delete'),
    path('halls/', views.hall_list, name='hall_list'),
    path('halls/new/', views.hall_create, name='hall_create'),
    path('halls/<int:pk>/edit/', views.hall_edit, name='hall_edit'),
    path('halls/<int:pk>/rows/<int:row_number>/delete/', views.hall_row_delete, name='hall_row_delete'),
    path('halls/<int:pk>/delete/', views.hall_delete, name='hall_delete'),
    # Репертуар и сеансы
    path('plays/', views.play_list, name='play_list'),
    path('plays/new/', views.play_create, name='play_create'),
    path('plays/<int:pk>/edit/', views.play_edit, name='play_edit'),
    path('plays/<int:pk>/delete/', views.play_delete, name='play_delete'),
    path('plays/<int:play_pk>/roles/new/', views.play_role_create, name='play_role_create'),
    path('plays/<int:play_pk>/roles/<int:pk>/edit/', views.play_role_edit, name='play_role_edit'),
    path('plays/<int:play_pk>/roles/<int:pk>/delete/', views.play_role_delete, name='play_role_delete'),
    path('performances/', views.performance_list, name='performance_list'),
    path('performances/new/', views.performance_create, name='performance_create'),
    path('assignments/', views.assignment_list, name='assignment_list'),
    path('assignments/new/', views.assignment_create, name='assignment_create'),
    path('tickets/sale/', views.ticket_sale, name='ticket_sale'),
    path('tickets/sale/success/', views.ticket_sale_success, name='ticket_sale_success'),
    path('tickets/pdf/all/', views.tickets_pdf_all, name='tickets_pdf_all'),
    path('tickets/<int:pk>/pdf/', views.ticket_pdf, name='ticket_pdf'),
    path('tickets/<int:pk>/cancel/', views.ticket_cancel, name='ticket_cancel'),
    path('subscriptions/', views.subscription_list, name='subscription_list'),
    path('subscriptions/new/', views.subscription_create, name='subscription_create'),
    path('reports/', views.reports, name='reports'),
    path('reports/<str:report_type>/', views.report_download, name='report_download'),
]
