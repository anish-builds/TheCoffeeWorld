"""Menu display helpers."""

from django.db.models import Prefetch

from menu.models import MenuCategory, MenuItem

# Fallback images for seeded items without uploaded media (matches original frontend).
ITEM_IMAGE_URLS = {
    'espresso': 'https://images.unsplash.com/photo-1510591509098-f4fdc6d0ff04?q=80&w=800&auto=format&fit=crop',
    'cappuccino': 'https://images.unsplash.com/photo-1534778101976-62847782c213?q=80&w=800&auto=format&fit=crop',
    'cafe-latte': 'https://images.unsplash.com/photo-1561047029-3000c68339ca?q=80&w=800&auto=format&fit=crop',
    'americano': 'https://images.unsplash.com/photo-1551030173-122aabc4489c?q=80&w=800&auto=format&fit=crop',
    'iced-latte': 'https://images.unsplash.com/photo-1461023058943-07fcbe16d735?q=80&w=800&auto=format&fit=crop',
    'cold-brew': 'https://images.unsplash.com/photo-1517701550927-30cf4ba1dba5?q=80&w=800&auto=format&fit=crop',
    'iced-mocha': 'https://images.unsplash.com/photo-1592663527359-cf6642f54cff?q=80&w=800&auto=format&fit=crop',
    'masala-chai': 'https://images.unsplash.com/photo-1571934811356-5cc061b6821f?q=80&w=800&auto=format&fit=crop',
    'green-tea': 'https://images.unsplash.com/photo-1627435601361-ec25f5b1d0e5?q=80&w=800&auto=format&fit=crop',
    'butter-croissant': 'https://images.unsplash.com/photo-1555507036-ab1f4038808a?q=80&w=800&auto=format&fit=crop',
    'chocolate-brownie': 'https://images.unsplash.com/photo-1606313564200-e75d5e30476c?q=80&w=800&auto=format&fit=crop',
    'club-sandwich': 'https://images.unsplash.com/photo-1567234669003-dce7a7a88821?q=80&w=800&auto=format&fit=crop',
}

CATEGORY_IMAGE_URLS = {
    'hot-coffee': 'https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?q=80&w=800&auto=format&fit=crop',
    'cold-coffee': 'https://images.unsplash.com/photo-1461023058943-07fcbe16d735?q=80&w=800&auto=format&fit=crop',
    'tea': 'https://images.unsplash.com/photo-1571934811356-5cc061b6821f?q=80&w=800&auto=format&fit=crop',
    'pastries': 'https://images.unsplash.com/photo-1509440159596-0249088772ff?q=80&w=800&auto=format&fit=crop',
    'snacks': 'https://images.unsplash.com/photo-1567234669003-dce7a7a88821?q=80&w=800&auto=format&fit=crop',
}

DEFAULT_ITEM_IMAGE = (
    'https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?q=80&w=800&auto=format&fit=crop'
)
DEFAULT_CATEGORY_IMAGE = DEFAULT_ITEM_IMAGE


def get_item_image_url(menu_item: MenuItem) -> str:
    if menu_item.image:
        return menu_item.image.url
    return ITEM_IMAGE_URLS.get(menu_item.slug, DEFAULT_ITEM_IMAGE)


def get_category_image_url(category: MenuCategory) -> str:
    if category.image:
        return category.image.url
    return CATEGORY_IMAGE_URLS.get(category.slug, DEFAULT_CATEGORY_IMAGE)


def get_active_categories():
    """Active categories that have at least one available menu item."""
    return (
        MenuCategory.objects.filter(is_active=True)
        .prefetch_related(
            Prefetch(
                'menu_items',
                queryset=MenuItem.objects.filter(is_available=True).order_by('display_order', 'name'),
            )
        )
        .order_by('display_order', 'name')
    )


def get_available_menu_items():
    return (
        MenuItem.objects.filter(is_available=True, category__is_active=True)
        .select_related('category')
        .order_by('category__display_order', 'display_order', 'name')
    )


def get_featured_menu_items(limit=6):
    return (
        MenuItem.objects.filter(
            is_available=True,
            is_featured=True,
            category__is_active=True,
        )
        .select_related('category')
        .order_by('display_order', 'name')[:limit]
    )
