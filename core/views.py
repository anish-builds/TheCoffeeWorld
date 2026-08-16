"""Core views — homepage and newsletter signup."""

from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from core.models import NewsletterSubscriber
from menu.utils import get_active_categories, get_featured_menu_items


def home(request):
    categories = get_active_categories()
    featured_items = get_featured_menu_items()
    return render(request, 'coffeeworld.html', {
        'categories': categories,
        'featured_items': featured_items,
    })


@require_POST
def newsletter_signup(request):
    """Handle newsletter subscription via AJAX or form POST."""
    email = request.POST.get('email', '').strip().lower()

    # Validate
    try:
        validate_email(email)
    except ValidationError:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'ok': False, 'error': 'Please enter a valid email address.'})
        messages.error(request, 'Please enter a valid email address.')
        return render(request, 'coffeeworld.html', {
            'categories': get_active_categories(),
            'featured_items': get_featured_menu_items(),
            'newsletter_error': 'Please enter a valid email address.',
        })

    # Save
    subscriber, created = NewsletterSubscriber.objects.get_or_create(
        email=email,
        defaults={'is_active': True},
    )
    if not created:
        # Already subscribed — re-activate silently
        if not subscriber.is_active:
            subscriber.is_active = True
            subscriber.save(update_fields=['is_active'])
        msg = "You're already subscribed — we'll keep you updated!"
    else:
        msg = "Thank you for subscribing! We'll keep you in the loop."

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'ok': True, 'message': msg})

    messages.success(request, msg)
    return render(request, 'coffeeworld.html', {
        'categories': get_active_categories(),
        'featured_items': get_featured_menu_items(),
        'newsletter_success': msg,
    })
