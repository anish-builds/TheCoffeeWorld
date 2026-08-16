"""Staff-only ordering views: table selection, cart, checkout, bill."""

import json
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from menu.models import MenuItem
from menu.utils import get_active_categories, get_available_menu_items
from orders.forms import CheckoutForm
from orders.models import Order, OrderStatus
from orders.services import calculate_order_totals, create_order
from tables.models import CafeTable, TableStatus

# ─── session helpers ──────────────────────────────────────────────────────────

CART_KEY = 'coffee_world_cart'
TABLE_KEY = 'selected_table_id'


def staff_required(view_func):
    """Decorator to require both authentication and staff status.
    Redirects to staff login page if not authenticated or not staff.
    """
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:staff_login')
        if not request.user.is_staff:
            return redirect('accounts:staff_login')
        return view_func(request, *args, **kwargs)
    return wrapped_view


def _get_cart(request) -> dict:
    """Return cart dict: {str(menu_item_id): {'qty': int, 'note': str}}."""
    return request.session.get(CART_KEY, {})


def _save_cart(request, cart: dict):
    request.session[CART_KEY] = cart
    request.session.modified = True


def _clear_cart(request):
    request.session.pop(CART_KEY, None)
    request.session.pop(TABLE_KEY, None)
    request.session.modified = True


def _cart_totals(cart: dict) -> dict:
    """Compute subtotal from cart + live DB prices. Returns totals dict."""
    if not cart:
        return {'subtotal': Decimal('0.00'), 'tax': Decimal('0.00'),
                'total': Decimal('0.00'), 'discount': Decimal('0.00'), 'item_count': 0}

    item_ids = [int(k) for k in cart]
    items_qs = MenuItem.objects.filter(pk__in=item_ids).select_related('category')
    price_map = {str(item.pk): item.price for item in items_qs}

    subtotal = Decimal('0.00')
    item_count = 0
    for key, entry in cart.items():
        price = price_map.get(key, Decimal('0.00'))
        subtotal += price * int(entry['qty'])
        item_count += int(entry['qty'])

    totals = calculate_order_totals(subtotal)
    totals['item_count'] = item_count
    return totals


def _enrich_cart(cart: dict) -> list:
    """Return list of dicts with full item data + qty + note for rendering."""
    if not cart:
        return []
    item_ids = [int(k) for k in cart]
    items_qs = MenuItem.objects.filter(pk__in=item_ids).select_related('category')
    item_map = {str(item.pk): item for item in items_qs}
    lines = []
    for key, entry in cart.items():
        item = item_map.get(key)
        if item:
            qty = int(entry['qty'])
            lines.append({
                'item': item,
                'qty': qty,
                'note': entry.get('note', ''),
                'line_total': item.price * qty,
            })
    return lines


# ─── table selection ──────────────────────────────────────────────────────────

@staff_required
def select_table(request):
    """Show available tables and let the staff pick one for an order."""
    tables = CafeTable.objects.filter(
        is_active=True,
        status=TableStatus.AVAILABLE,
    ).order_by('table_number')

    if request.method == 'POST':
        table_id = request.POST.get('table_id')
        if not table_id:
            messages.error(request, 'Please select a table.')
            return redirect('orders:select_table')
        try:
            table = CafeTable.objects.get(pk=table_id, is_active=True, status=TableStatus.AVAILABLE)
        except CafeTable.DoesNotExist:
            messages.error(request, 'That table is no longer available. Please choose another.')
            return redirect('orders:select_table')
        request.session[TABLE_KEY] = table.pk
        request.session.modified = True
        return redirect('orders:menu_order')

    return render(request, 'orders/select_table.html', {
        'tables': tables,
    })


# ─── menu + cart view ─────────────────────────────────────────────────────────

@staff_required
def menu_order(request):
    """Menu page with cart sidebar — requires table selection first."""
    table_id = request.session.get(TABLE_KEY)
    if not table_id:
        messages.info(request, 'Please select your table first.')
        return redirect('orders:select_table')

    try:
        table = CafeTable.objects.get(pk=table_id, is_active=True, status=TableStatus.AVAILABLE)
    except CafeTable.DoesNotExist:
        messages.error(request, 'Your table is no longer available. Please select again.')
        _clear_cart(request)
        return redirect('orders:select_table')

    categories = get_active_categories()
    menu_items = get_available_menu_items()
    cart = _get_cart(request)
    cart_lines = _enrich_cart(cart)
    totals = _cart_totals(cart)

    return render(request, 'orders/menu_order.html', {
        'table': table,
        'categories': categories,
        'menu_items': menu_items,
        'cart_lines': cart_lines,
        'totals': totals,
    })


# ─── cart API (JSON) ──────────────────────────────────────────────────────────

@staff_required
@require_POST
def cart_add(request):
    """Add or update an item in the cart. Expects JSON body."""
    try:
        data = json.loads(request.body)
        item_id = str(int(data['item_id']))
        qty = int(data.get('qty', 1))
        note = str(data.get('note', ''))[:255]
    except (KeyError, ValueError, json.JSONDecodeError):
        return HttpResponseBadRequest('Invalid request.')

    if qty <= 0:
        return HttpResponseBadRequest('Quantity must be positive.')

    # Verify item exists and is available
    try:
        item = MenuItem.objects.get(pk=item_id, is_available=True, category__is_active=True)
    except MenuItem.DoesNotExist:
        return JsonResponse({'error': 'Item not available.'}, status=400)

    cart = _get_cart(request)
    if item_id in cart:
        cart[item_id]['qty'] += qty
        if note:
            cart[item_id]['note'] = note
    else:
        cart[item_id] = {'qty': qty, 'note': note}
    _save_cart(request, cart)

    totals = _cart_totals(cart)
    return JsonResponse({
        'ok': True,
        'item_count': totals['item_count'],
        'subtotal': str(totals['subtotal']),
        'tax': str(totals['tax']),
        'total': str(totals['total']),
        'message': f'{item.name} added to your order.',
    })


@staff_required
@require_POST
def cart_update(request):
    """Set exact quantity for an item (0 = remove)."""
    try:
        data = json.loads(request.body)
        item_id = str(int(data['item_id']))
        qty = int(data['qty'])
    except (KeyError, ValueError, json.JSONDecodeError):
        return HttpResponseBadRequest('Invalid request.')

    cart = _get_cart(request)
    if qty <= 0:
        cart.pop(item_id, None)
    else:
        if item_id in cart:
            cart[item_id]['qty'] = qty
    _save_cart(request, cart)

    totals = _cart_totals(cart)
    return JsonResponse({
        'ok': True,
        'item_count': totals['item_count'],
        'subtotal': str(totals['subtotal']),
        'tax': str(totals['tax']),
        'total': str(totals['total']),
    })


@staff_required
@require_POST
def cart_remove(request):
    """Remove one item entirely from the cart."""
    try:
        data = json.loads(request.body)
        item_id = str(int(data['item_id']))
    except (KeyError, ValueError, json.JSONDecodeError):
        return HttpResponseBadRequest('Invalid request.')

    cart = _get_cart(request)
    cart.pop(item_id, None)
    _save_cart(request, cart)

    totals = _cart_totals(cart)
    return JsonResponse({
        'ok': True,
        'item_count': totals['item_count'],
        'subtotal': str(totals['subtotal']),
        'tax': str(totals['tax']),
        'total': str(totals['total']),
    })


@staff_required
def cart_detail(request):
    """Render the cart summary page before checkout."""
    table_id = request.session.get(TABLE_KEY)
    if not table_id:
        return redirect('orders:select_table')

    try:
        table = CafeTable.objects.get(pk=table_id, is_active=True, status=TableStatus.AVAILABLE)
    except CafeTable.DoesNotExist:
        messages.error(request, 'Your table is no longer available.')
        _clear_cart(request)
        return redirect('orders:select_table')

    cart = _get_cart(request)
    cart_lines = _enrich_cart(cart)
    totals = _cart_totals(cart)

    return render(request, 'orders/cart.html', {
        'table': table,
        'cart_lines': cart_lines,
        'totals': totals,
    })


# ─── checkout ─────────────────────────────────────────────────────────────────

@staff_required
def checkout(request):
    """Customer enters their name and confirms the order."""
    table_id = request.session.get(TABLE_KEY)
    if not table_id:
        return redirect('orders:select_table')

    try:
        table = CafeTable.objects.get(pk=table_id, is_active=True, status=TableStatus.AVAILABLE)
    except CafeTable.DoesNotExist:
        messages.error(request, 'Your table is no longer available.')
        _clear_cart(request)
        return redirect('orders:select_table')

    cart = _get_cart(request)
    if not cart:
        messages.info(request, 'Your cart is empty. Add some items first.')
        return redirect('orders:menu_order')

    cart_lines = _enrich_cart(cart)
    totals = _cart_totals(cart)

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            cart_items = [
                {
                    'menu_item_id': int(k),
                    'quantity': v['qty'],
                    'note': v.get('note', ''),
                }
                for k, v in cart.items()
            ]
            try:
                order = create_order(
                    table=table,
                    customer_name=form.cleaned_data['customer_name'],
                    customer_phone=form.cleaned_data['customer_phone'],
                    note=form.cleaned_data['note'],
                    cart_items=cart_items,
                )
            except ValueError as exc:
                messages.error(request, str(exc))
                return render(request, 'orders/checkout.html', {
                    'form': form,
                    'table': table,
                    'cart_lines': cart_lines,
                    'totals': totals,
                })

            _clear_cart(request)
            messages.success(request, f'Order {order.order_number} placed successfully!')
            return redirect('orders:order_confirmation', pk=order.pk)
    else:
        form = CheckoutForm()

    return render(request, 'orders/checkout.html', {
        'form': form,
        'table': table,
        'cart_lines': cart_lines,
        'totals': totals,
    })


# ─── order confirmation ────────────────────────────────────────────────────────

@staff_required
def order_confirmation(request, pk):
    """Show order confirmation with number and summary."""
    order = get_object_or_404(Order, pk=pk)
    return render(request, 'orders/confirmation.html', {'order': order})


# ─── bill / thermal receipt ───────────────────────────────────────────────────

@staff_required
def order_bill(request, pk):
    """Printable thermal-style bill for an order (customer access by PK + order_number check).
    Customers are redirected here from their own confirmation page so PK is already known to them.
    For additional security the order number is shown but PK enumeration risk is low in a cafe context.
    Staff access goes through /staff/orders/<pk>/bill/ which is login-protected.
    """
    order = get_object_or_404(Order.objects.prefetch_related('items__menu_item'), pk=pk)
    return render(request, 'orders/bill.html', {'order': order})
