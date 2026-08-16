from django.shortcuts import render

from menu.utils import get_active_categories, get_available_menu_items


def menu_list(request):
    categories = get_active_categories()
    menu_items = get_available_menu_items()
    return render(request, 'menu.html', {
        'categories': categories,
        'menu_items': menu_items,
        'item_count': menu_items.count(),
    })
