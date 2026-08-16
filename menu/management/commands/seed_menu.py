"""Seed menu categories and items from the original frontend data."""

from decimal import Decimal

from django.core.management.base import BaseCommand

from menu.models import MenuCategory, MenuItem


CATEGORIES = [
    {
        'name': 'Hot Coffee',
        'slug': 'hot-coffee',
        'description': 'Freshly pulled espresso drinks served hot.',
        'display_order': 1,
    },
    {
        'name': 'Cold Coffee',
        'slug': 'cold-coffee',
        'description': 'Refreshing iced and cold brew beverages.',
        'display_order': 2,
    },
    {
        'name': 'Tea',
        'slug': 'tea',
        'description': 'Hot teas brewed to order.',
        'display_order': 3,
    },
    {
        'name': 'Pastries & Desserts',
        'slug': 'pastries',
        'description': 'Fresh pastries and sweet treats.',
        'display_order': 4,
    },
    {
        'name': 'Snacks',
        'slug': 'snacks',
        'description': 'Light bites and savoury snacks.',
        'display_order': 5,
    },
]

MENU_ITEMS = [
    {
        'category': 'hot-coffee',
        'name': 'Espresso',
        'price': '150.00',
        'description': 'A bold, concentrated shot pulled fresh from single-origin beans.',
        'is_featured': True,
        'display_order': 1,
    },
    {
        'category': 'hot-coffee',
        'name': 'Cappuccino',
        'price': '180.00',
        'description': 'Espresso balanced with steamed milk and a thick layer of foam.',
        'display_order': 2,
    },
    {
        'category': 'hot-coffee',
        'name': 'Café Latte',
        'price': '190.00',
        'description': 'Smooth espresso with steamed milk, finished with light latte art.',
        'display_order': 3,
    },
    {
        'category': 'hot-coffee',
        'name': 'Americano',
        'price': '160.00',
        'description': 'Espresso lengthened with hot water for a lighter, clean cup.',
        'display_order': 4,
    },
    {
        'category': 'cold-coffee',
        'name': 'Iced Latte',
        'price': '220.00',
        'description': 'Chilled espresso and cold milk poured over ice, lightly sweetened.',
        'is_featured': True,
        'display_order': 1,
    },
    {
        'category': 'cold-coffee',
        'name': 'Cold Brew',
        'price': '210.00',
        'description': 'Slow-steeped for 18 hours for a smooth, naturally sweet finish.',
        'display_order': 2,
    },
    {
        'category': 'cold-coffee',
        'name': 'Iced Mocha',
        'price': '240.00',
        'description': 'Espresso, chocolate and cold milk over ice, topped with cream.',
        'is_featured': True,
        'display_order': 3,
    },
    {
        'category': 'tea',
        'name': 'Masala Chai',
        'price': '100.00',
        'description': 'Black tea simmered with milk and warming Nepali-style spices.',
        'display_order': 1,
    },
    {
        'category': 'tea',
        'name': 'Green Tea',
        'price': '120.00',
        'description': 'A light, grassy brew served hot with a slice of lemon on request.',
        'display_order': 2,
    },
    {
        'category': 'pastries',
        'name': 'Butter Croissant',
        'price': '180.00',
        'description': 'Flaky, all-butter croissant baked fresh every morning.',
        'display_order': 1,
    },
    {
        'category': 'pastries',
        'name': 'Chocolate Brownie',
        'price': '160.00',
        'description': 'Rich, fudgy brownie — the perfect pairing for a hot cup of coffee.',
        'is_available': False,
        'display_order': 2,
    },
    {
        'category': 'snacks',
        'name': 'Club Sandwich',
        'price': '250.00',
        'description': 'Layered sandwich with egg, chicken and fresh vegetables.',
        'display_order': 1,
    },
]


class Command(BaseCommand):
    help = 'Seed Coffee World menu categories and items'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Delete existing menu data before seeding',
        )

    def handle(self, *args, **options):
        if options['clear']:
            MenuItem.objects.all().delete()
            MenuCategory.objects.all().delete()
            self.stdout.write('Cleared existing menu data.')

        category_map = {}
        for data in CATEGORIES:
            category, created = MenuCategory.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'name': data['name'],
                    'description': data['description'],
                    'display_order': data['display_order'],
                    'is_active': True,
                },
            )
            category_map[data['slug']] = category
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'{action} category: {category.name}')

        for data in MENU_ITEMS:
            category = category_map[data['category']]
            item, created = MenuItem.objects.update_or_create(
                category=category,
                name=data['name'],
                defaults={
                    'description': data['description'],
                    'price': Decimal(data['price']),
                    'is_available': data.get('is_available', True),
                    'is_featured': data.get('is_featured', False),
                    'display_order': data['display_order'],
                },
            )
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'{action} item: {item.name} — Rs. {item.price}')

        self.stdout.write(self.style.SUCCESS('Menu seed complete.'))
