from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from menu.models import MenuCategory, MenuItem


class MenuModelTests(TestCase):
    def setUp(self):
        self.category = MenuCategory.objects.create(name='Coffee', display_order=1)

    def test_category_creation(self):
        self.assertEqual(str(self.category), 'Coffee')
        self.assertTrue(self.category.slug)

    def test_menu_item_creation(self):
        item = MenuItem.objects.create(
            category=self.category,
            name='Espresso',
            price=Decimal('180.00'),
        )
        self.assertEqual(item.price, Decimal('180.00'))
        self.assertTrue(item.slug)

    def test_negative_price_rejected(self):
        item = MenuItem(
            category=self.category,
            name='Bad Item',
            price=Decimal('-1.00'),
        )
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_unavailable_item_flag(self):
        item = MenuItem.objects.create(
            category=self.category,
            name='Sold Out Latte',
            price=Decimal('250.00'),
            is_available=False,
        )
        self.assertFalse(item.is_available)
