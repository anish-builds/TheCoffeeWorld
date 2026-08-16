"""
Load the actual Coffee World Kalinageshwor menu into the database.

Safe to run multiple times (idempotent):
  - Categories are created or updated by slug.
  - Items are created or updated by (category, name).
  - Existing test/placeholder categories and items are deactivated
    (NOT deleted — they may have order history tied to them).
  - Babai Tea: added with is_available=False; price set to 0 with a
    note explaining the price was not confirmed.
  - Burger: price set to Rs. 150; description states "Sm Rs. 150 /
    Lg Rs. 200 — confirm size when ordering."
"""

from decimal import Decimal

from django.core.management.base import BaseCommand

from menu.models import MenuCategory, MenuItem

# ── Real categories (ordered for display) ─────────────────────────────────────
CATEGORIES = [
    {
        'slug': 'coffee',
        'name': 'Coffee',
        'description': 'Espresso-based and brewed coffee drinks.',
        'display_order': 1,
    },
    {
        'slug': 'tea',
        'name': 'Tea',
        'description': 'Hot and iced teas.',
        'display_order': 2,
    },
    {
        'slug': 'other-beverages',
        'name': 'Other Beverages',
        'description': 'Hot chocolate, milk, lassi and more.',
        'display_order': 3,
    },
    {
        'slug': 'food-snacks',
        'name': 'Food & Snacks',
        'description': 'Light meals and snacks.',
        'display_order': 4,
    },
    {
        'slug': 'cigarettes',
        'name': 'Cigarettes & Tobacco',
        'description': 'Tobacco products.',
        'display_order': 5,
    },
]

# ── Real menu items ────────────────────────────────────────────────────────────
# Babai Tea: price unknown — added as unavailable, price=0, description explains.
# Burger: two sizes (150/200) — stored as 150; description clarifies.
MENU_ITEMS = [
    # Coffee
    {'category': 'coffee', 'name': 'Americano',               'price': '100.00', 'order': 1},
    {'category': 'coffee', 'name': 'Americano Double Shot (D)','price': '120.00', 'order': 2},
    {'category': 'coffee', 'name': 'Espresso',                 'price': '90.00',  'order': 3},
    {'category': 'coffee', 'name': 'Cappuccino',               'price': '150.00', 'order': 4},
    {'category': 'coffee', 'name': 'Ice Americano',            'price': '150.00', 'order': 5},
    {'category': 'coffee', 'name': 'Ice Latte',                'price': '180.00', 'order': 6},
    {'category': 'coffee', 'name': 'Ice Mocha',                'price': '190.00', 'order': 7},
    {'category': 'coffee', 'name': 'Caramel Mocha',            'price': '190.00', 'order': 8},

    # Tea
    {'category': 'tea', 'name': 'Milk Tea',      'price': '30.00',  'order': 1},
    {'category': 'tea', 'name': 'Black Tea',     'price': '20.00',  'order': 2},
    {'category': 'tea', 'name': 'Lemon Tea',     'price': '25.00',  'order': 3},
    {'category': 'tea', 'name': 'Hot Lemon',     'price': '35.00',  'order': 4},
    {'category': 'tea', 'name': 'Ice Peach Tea', 'price': '120.00', 'order': 5},
    {'category': 'tea', 'name': 'Ice Apple Tea', 'price': '120.00', 'order': 6},
    {
        'category': 'tea',
        'name': 'Babai Tea',
        'price': '0.00',
        'order': 7,
        'available': False,
        'description': 'Price not confirmed — ask staff for current price.',
    },

    # Other Beverages
    {'category': 'other-beverages', 'name': 'Hot Chocolate', 'price': '130.00', 'order': 1},
    {'category': 'other-beverages', 'name': 'Hot Milk',      'price': '35.00',  'order': 2},
    {'category': 'other-beverages', 'name': 'Plain Lassi',   'price': '100.00', 'order': 3},
    {'category': 'other-beverages', 'name': 'Banana Lassi',  'price': '120.00', 'order': 4},

    # Food & Snacks
    {'category': 'food-snacks', 'name': 'Chana',        'price': '30.00',  'order': 1},
    {'category': 'food-snacks', 'name': 'Egg',          'price': '30.00',  'order': 2},
    {'category': 'food-snacks', 'name': 'Momo – Veg',   'price': '180.00', 'order': 3},
    {'category': 'food-snacks', 'name': 'Momo – Chicken','price': '150.00', 'order': 4},
    {
        'category': 'food-snacks',
        'name': 'Burger',
        'price': '150.00',
        'order': 5,
        'description': 'Sm Rs. 150 / Lg Rs. 200 — confirm size when ordering.',
    },
    {'category': 'food-snacks', 'name': 'Chatpate',     'price': '60.00',  'order': 6},

    # Cigarettes & Tobacco
    {'category': 'cigarettes', 'name': 'Shikhar Ice', 'price': '95.00', 'order': 1},
    {'category': 'cigarettes', 'name': 'Surya',       'price': '30.00', 'order': 2},
]

# Slugs of placeholder/test categories to deactivate
PLACEHOLDER_CATEGORY_SLUGS = ['bakery-item', 'new-category', 'hot-coffee', 'cold-coffee',
                               'pastries', 'snacks']


class Command(BaseCommand):
    help = 'Load the real Coffee World menu (idempotent — safe to re-run)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('Loading real Coffee World menu…'))

        # ── 1. Deactivate old/placeholder categories ──────────────────────────
        deactivated_cats = 0
        for slug in PLACEHOLDER_CATEGORY_SLUGS:
            updated = MenuCategory.objects.filter(slug=slug).update(is_active=False)
            if updated:
                deactivated_cats += updated
                self.stdout.write(f'  Deactivated category: {slug!r}')

        # Deactivate items that belong to deactivated categories
        from menu.models import MenuCategory as MC
        old_cat_ids = list(
            MC.objects.filter(slug__in=PLACEHOLDER_CATEGORY_SLUGS).values_list('pk', flat=True)
        )
        if old_cat_ids:
            deactivated_items = MenuItem.objects.filter(
                category_id__in=old_cat_ids
            ).update(is_available=False)
            if deactivated_items:
                self.stdout.write(f'  Deactivated {deactivated_items} items from old categories')

        # ── 2. Create/update real categories ─────────────────────────────────
        category_map = {}
        for data in CATEGORIES:
            cat, created = MenuCategory.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'name': data['name'],
                    'description': data['description'],
                    'display_order': data['display_order'],
                    'is_active': True,
                },
            )
            category_map[data['slug']] = cat
            verb = 'Created' if created else 'Updated'
            self.stdout.write(f'  {verb} category: {cat.name}')

        # ── 3. Create/update menu items ───────────────────────────────────────
        for data in MENU_ITEMS:
            cat = category_map[data['category']]
            defaults = {
                'price': Decimal(data['price']),
                'display_order': data['order'],
                'is_available': data.get('available', True),
                'is_featured': data.get('featured', False),
            }
            if 'description' in data:
                defaults['description'] = data['description']

            item, created = MenuItem.objects.update_or_create(
                category=cat,
                name=data['name'],
                defaults=defaults,
            )
            verb = 'Created' if created else 'Updated'
            avail_note = '' if item.is_available else ' [UNAVAILABLE]'
            self.stdout.write(f'  {verb} item: {item.name} — Rs. {item.price}{avail_note}')

        # ── 4. Summary ────────────────────────────────────────────────────────
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('Done! Real menu loaded.'))
        self.stdout.write('')
        self.stdout.write(self.style.WARNING(
            'NOTE — two items need your attention:\n'
            '  • Babai Tea: price unknown → stored as Rs. 0, is_available=False.\n'
            '    Update the price via Django Admin (/admin/) when confirmed.\n'
            '  • Burger: two sizes exist (Rs. 150 small / Rs. 200 large).\n'
            '    Stored as Rs. 150. Description says "confirm size when ordering."\n'
            '    If you want two separate items, add "Burger (Large)" manually via Admin.'
        ))
