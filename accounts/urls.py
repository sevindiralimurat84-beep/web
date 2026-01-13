from django.urls import path
from .views import (
    home, EmailLoginView, register, logout_view, profile,
    password_reset_request, password_reset_code, password_reset_confirm
)

urlpatterns = [
    path('giris/', EmailLoginView.as_view(), name='login'),
    path('cikis/', logout_view, name='logout'),
    path('uye-ol/', register, name='register'),
    path('profil/', profile, name='profile'),
    path('sifre-sifirla/', password_reset_request, name='password_reset_request'),
    path('sifre-sifirla/kod/', password_reset_code, name='password_reset_code'),
    path('sifre-sifirla/yeni-sifre/', password_reset_confirm, name='password_reset_confirm'),
]
