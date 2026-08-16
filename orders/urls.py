from django.urls import path

from . import views

app_name = 'orders'

urlpatterns = [
    path('table/', views.select_table, name='select_table'),
    path('order/', views.menu_order, name='menu_order'),
    path('cart/', views.cart_detail, name='cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('confirmation/<int:pk>/', views.order_confirmation, name='order_confirmation'),
    path('bill/<int:pk>/', views.order_bill, name='order_bill'),
    # Cart API (JSON)
    path('cart/add/', views.cart_add, name='cart_add'),
    path('cart/update/', views.cart_update, name='cart_update'),
    path('cart/remove/', views.cart_remove, name='cart_remove'),
]
