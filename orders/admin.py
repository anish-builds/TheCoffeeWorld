from django.contrib import admin

from orders.models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('menu_item', 'quantity', 'unit_price', 'subtotal', 'note')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'table',
        'customer_name',
        'status',
        'total',
        'created_at',
    )
    list_filter = ('status', 'created_at', 'table')
    search_fields = ('order_number', 'customer_name', 'customer_phone')
    readonly_fields = (
        'order_number',
        'subtotal',
        'tax',
        'discount',
        'total',
        'created_at',
        'updated_at',
        'completed_at',
    )
    ordering = ('-created_at',)
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'menu_item', 'quantity', 'unit_price', 'subtotal')
    list_filter = ('order__status',)
    search_fields = ('order__order_number', 'menu_item__name')
    readonly_fields = ('subtotal',)
