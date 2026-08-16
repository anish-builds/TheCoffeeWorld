from django.core.exceptions import ValidationError
from django.test import TestCase

from tables.models import CafeTable, TableStatus


class CafeTableModelTests(TestCase):
    def test_available_table_can_be_selected(self):
        table = CafeTable.objects.create(table_number=1, capacity=4)
        self.assertTrue(table.is_selectable_by_customer)

    def test_occupied_table_cannot_be_selected(self):
        table = CafeTable.objects.create(
            table_number=2,
            capacity=4,
            status=TableStatus.OCCUPIED,
        )
        self.assertFalse(table.is_selectable_by_customer)

    def test_zero_capacity_rejected(self):
        table = CafeTable(table_number=3, capacity=0)
        with self.assertRaises(ValidationError):
            table.full_clean()
