from decimal import Decimal

from django.test import TestCase

from menu.models import MenuCategory, MenuItem
from orders.models import Order, OrderItem, OrderStatus
from orders.services import calculate_order_totals, change_order_status
from tables.models import CafeTable


class OrderServiceTests(TestCase):
    def setUp(self):
        self.category = MenuCategory.objects.create(name='Coffee')
        self.item = MenuItem.objects.create(
            category=self.category,
            name='Cappuccino',
            price=Decimal('250.00'),
        )
        self.table = CafeTable.objects.create(table_number=1, capacity=4)
        self.order = Order.objects.create(
            order_number='CW-20260814-001',
            table=self.table,
            customer_name='John',
            subtotal=Decimal('500.00'),
            tax=Decimal('65.00'),
            total=Decimal('565.00'),
        )

    def test_order_item_price_snapshot(self):
        line = OrderItem.create_from_menu_item(
            order=self.order,
            menu_item=self.item,
            quantity=2,
        )
        self.assertEqual(line.unit_price, Decimal('250.00'))
        self.assertEqual(line.subtotal, Decimal('500.00'))

        self.item.price = Decimal('300.00')
        self.item.save()
        line.refresh_from_db()
        self.assertEqual(line.unit_price, Decimal('250.00'))

    def test_calculate_order_totals(self):
        totals = calculate_order_totals(Decimal('850.00'))
        self.assertEqual(totals['subtotal'], Decimal('850.00'))
        self.assertEqual(totals['tax'], Decimal('110.50'))
        self.assertEqual(totals['total'], Decimal('960.50'))

    def test_valid_status_transition(self):
        change_order_status(self.order, OrderStatus.CONFIRMED)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.CONFIRMED)

    def test_invalid_status_transition(self):
        with self.assertRaises(ValueError):
            change_order_status(self.order, OrderStatus.PAID)
