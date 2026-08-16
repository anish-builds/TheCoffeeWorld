from django.urls import path

from accounts import views as account_views
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_home, name='home'),
    path('login/', account_views.staff_login, name='staff_login'),  # /staff/login/ route
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/status/', views.order_change_status, name='order_change_status'),
    path('orders/<int:pk>/delete/', views.order_delete, name='order_delete'),
    path('orders/<int:pk>/bill/', views.staff_bill, name='order_bill'),
    path('stats/', views.dashboard_stats_api, name='stats_api'),
    # Table management
    path('tables/', views.table_list, name='table_list'),
    path('tables/add/', views.table_add, name='table_add'),
    path('tables/<int:pk>/edit/', views.table_edit, name='table_edit'),
    path('tables/<int:pk>/status/', views.table_change_status, name='table_change_status'),
    path('tables/<int:pk>/toggle/', views.table_toggle_active, name='table_toggle_active'),
    path('tables/<int:pk>/delete/', views.table_delete, name='table_delete'),
    # Menu management
    path('menu/', views.menu_manage, name='menu_manage'),
    path('menu/<int:pk>/toggle/', views.menu_item_toggle, name='menu_item_toggle'),
]
