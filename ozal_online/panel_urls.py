# Yönetim paneli URL'leri

from django.urls import path
from . import panel_views

app_name = 'yonetim'

urlpatterns = [
    path('giris/', panel_views.panel_login_redirect, name='panel_login'),
    path('cikis/', panel_views.panel_logout, name='panel_logout'),
    path('', panel_views.dashboard, name='dashboard'),
    path('ayar-onizleme/', panel_views.settings_preview, name='settings_preview'),
    path('toplu-akademisyen-ekle/', panel_views.bulk_add_teachers, name='bulk_add_teachers'),
    path('<str:app_label>/<str:model_name>/', panel_views.model_list, name='model_list'),
    path('<str:app_label>/<str:model_name>/add/', panel_views.model_add, name='model_add'),
    path('<str:app_label>/<str:model_name>/<int:pk>/change/', panel_views.model_change, name='model_change'),
    path('<str:app_label>/<str:model_name>/<int:pk>/delete/', panel_views.model_delete, name='model_delete'),
]
