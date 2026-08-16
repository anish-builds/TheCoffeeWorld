"""Order business logic and calculations."""

from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.utils import get_tax_rate
from menu.models import MenuItem
from orders.models import Order, OrderItem, OrderStatus
from tables.models import CafeTable, TableStatus


VALID_STATUS_TRANSITIONS = {
    OrderStatus.PENDING:   {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID:      set(),
    OrderStatus.CANCELLED: set(),
    # Legacy statuses kept for historical data — no forward transitions
    OrderStatus.PREPARING: set(),
    OrderStatus.READY:     set(),
    OrderStatus.SERVED:    set(),
}


def calculate_order_totals(subtotal: Decimal, discount: Decimal = Decimal('0.00')) -> dict:
    """Calculate tax and total from subtotal. All values use Decimal."""
    subtotal = Decimal(subtotal).quantize(Decimal('0.01'))
    discount = Decimal(discount).quantize(Decimal('0.01'))
    taxable = max(subtotal - discount, Decimal('0.00'))
    tax = (taxable * get_tax_rate()).quantize(Decimal('0.01'))
    total = (taxable + tax).quantize(Decimal('0.01'))
    return {
        'subtotal': subtotal,
        'discount': discount,
        'tax': tax,
        'total': total,
    }


def generate_order_number() -> str:
    """Generate a unique human-readable order number: CW-YYYYMMDD-NNN."""
    prefix = getattr(settings, 'ORDER_NUMBER_PREFIX', 'CW')
    today = timezone.localdate()
    date_part = today.strftime('%Y%m%d')
    base = f'{prefix}-{date_part}-'

    last_order = (
        Order.objects.filter(order_number__startswith=base)
        .order_by('-order_number')
        .first()
    )
    if last_order:
        try:
            sequence = int(last_order.order_number.rsplit('-', 1)[-1]) + 1
        except (ValueError, IndexError):
            sequence = 1
    else:
        sequence = 1

    return f'{base}{sequence:03d}'


@transaction.atomic
def create_order(*, table, customer_name, customer_phone='', note='', cart_items, discount=Decimal('0.00')):
    """
    Create an order from validated cart items.

    cart_items: list of dicts with keys menu_item_id, quantity, note (optional).
    Prices are always fetched from the database — never trusted from the client.
    """
    if not cart_items:
        raise ValueError('Your cart is empty.')

    table = CafeTable.objects.select_for_update().get(pk=table.pk)
    if not table.is_selectable_by_customer:
        raise ValueError('Table is no longer available.')

    order = Order.objects.create(
        order_number=generate_order_number(),
        table=table,
        customer_name=customer_name,
        customer_phone=customer_phone,
        note=note,
        status=OrderStatus.PENDING,
    )

    subtotal = Decimal('0.00')
    for item_data in cart_items:
        menu_item = MenuItem.objects.select_for_update().get(pk=item_data['menu_item_id'])
        if not menu_item.is_available:
            raise ValueError(f'{menu_item.name} is currently unavailable.')
        if not menu_item.category.is_active:
            raise ValueError(f'{menu_item.name} is not available.')

        quantity = int(item_data['quantity'])
        if quantity <= 0:
            raise ValueError('Invalid quantity.')

        line = OrderItem.create_from_menu_item(
            order=order,
            menu_item=menu_item,
            quantity=quantity,
            note=item_data.get('note', ''),
        )
        subtotal += line.subtotal

    totals = calculate_order_totals(subtotal, discount)
    order.subtotal = totals['subtotal']
    order.discount = totals['discount']
    order.tax = totals['tax']
    order.total = totals['total']
    order.save(update_fields=['subtotal', 'discount', 'tax', 'total', 'updated_at'])

    table.status = TableStatus.OCCUPIED
    table.save(update_fields=['status', 'updated_at'])

    return order


def change_order_status(order: Order, new_status: str) -> Order:
    """Validate and apply an order status transition."""
    allowed = VALID_STATUS_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise ValueError(
            f'Cannot change status from {order.get_status_display()} '
            f'to {dict(OrderStatus.choices).get(new_status, new_status)}.'
        )

    order.status = new_status
    update_fields = ['status', 'updated_at']

    if new_status == OrderStatus.PAID:
        order.completed_at = timezone.now()
        update_fields.append('completed_at')

    # Save the order status FIRST so the DB reflects the new state,
    # then release the table (active-order check queries the DB).
    order.save(update_fields=update_fields)

    if new_status in (OrderStatus.PAID, OrderStatus.CANCELLED):
        _release_table_if_no_active_orders(order.table)

    return order


def mark_order_paid(order: Order) -> Order:
    """Shortcut to mark an order as paid."""
    return change_order_status(order, OrderStatus.PAID)


def _release_table_if_no_active_orders(table: CafeTable) -> None:
    """Set table to available when no active orders remain."""
    # Refresh from DB to avoid stale cached status on the Python object
    table.refresh_from_db(fields=['status'])
    has_active = table.orders.filter(
        status__in=[OrderStatus.PENDING, OrderStatus.CONFIRMED]
    ).exists()
    if not has_active and table.status == TableStatus.OCCUPIED:
        table.status = TableStatus.AVAILABLE
        table.save(update_fields=['status', 'updated_at'])
