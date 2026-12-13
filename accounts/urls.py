"""
URLs for the accounts app. All of these start with /accounts/

Format: path('address/', function_to_run, name='nickname')
Templates link to a page by its nickname: {% url 'login' %}
"""
from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),

    # Django's ready-made login and logout views. We only tell them which HTML page to use.
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('profile/', views.profile_view, name='profile'),
]
