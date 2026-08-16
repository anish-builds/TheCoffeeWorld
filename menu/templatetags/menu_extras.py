from django import template

from menu.utils import get_category_image_url, get_item_image_url

register = template.Library()


@register.filter
def item_image_url(menu_item):
    return get_item_image_url(menu_item)


@register.filter
def category_image_url(category):
    return get_category_image_url(category)
