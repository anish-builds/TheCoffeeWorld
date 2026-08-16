from django.contrib.auth import views as auth_views
from django.urls import path

from . import views as account_views

app_name = 'accounts'

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='registration/login.html'),
        name='login',
    ),
    path(
        'logout/',
        account_views.staff_logout,
        name='logout',
    ),
    path(
        'staff-login/',
        account_views.staff_login,
        name='staff_login',
    ),
]
