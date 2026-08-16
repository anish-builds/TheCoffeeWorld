"""Staff dashboard views — requires login + staff status."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from menu.models import MenuCategory, MenuItem
from orders.models import Order, OrderItem, OrderStatus
from orders.services import change_order_status
from tables.models import CafeTable, TableStatus


# ─── helpers ──────────────────────────────────────────────────────────────────

def _today_stats():
    today = timezone.localdate()
    today_orders = Order.objects.filter(created_at__date=today)
    revenue = today_orders.filter(status=OrderStatus.PAID).aggregate(
        total=Sum('total')
    )['total'] or Decimal('0.00')
    return {
        'orders_today':  today_orders.count(),
        'revenue_today': revenue,
        'pending':       today_orders.filter(status=OrderStatus.PENDING).count(),
        'confirmed':     today_orders.filter(status=OrderStatus.CONFIRMED).count(),
        'paid':          today_orders.filter(status=OrderStatus.PAID).count(),
    }


def _weekly_revenue():
    """Returns list of (date_str, revenue) for the last 7 days."""
    today = timezone.localdate()
    rows = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        rev = (
            Order.objects.filter(created_at__date=day, status=OrderStatus.PAID)
            .aggregate(total=Sum('total'))['total'] or Decimal('0.00')
        )
        rows.append({'date': day.strftime('%a'), 'revenue': float(rev)})
    return rows


# ─── dashboard home ───────────────────────────────────────────────────────────

@staff_member_required
def dashboard_home(request):
    stats = _today_stats()
    pending_orders = (
        Order.objects.filter(status=OrderStatus.PENDING)
        .select_related('table')
        .prefetch_related('items__menu_item')
        .order_by('created_at')
    )
    confirmed_orders = (
        Order.objects.filter(status=OrderStatus.CONFIRMED)
        .select_related('table')
        .prefetch_related('items__menu_item')
        .order_by('created_at')
    )
    recent_paid = (
        Order.objects.filter(status=OrderStatus.PAID)
        .select_related('table')
        .order_by('-completed_at')[:10]
    )
    tables = (
        CafeTable.objects.filter(is_active=True)
        .order_by('table_number')
    )
    # Enrich tables with active order
    tables_enriched = []
    for t in tables:
        active_order = _active_order_for_table(t)
        tables_enriched.append({'table': t, 'order': active_order})

    weekly = _weekly_revenue()

    return render(request, 'dashboard/home.html', {
        'stats': stats,
        'pending_orders': pending_orders,
        'confirmed_orders': confirmed_orders,
        'recent_paid': recent_paid,
        'tables_enriched': tables_enriched,
        'weekly_revenue': weekly,
    })


# ─── order list ───────────────────────────────────────────────────────────────

@staff_member_required
def order_list(request):
    status_filter = request.GET.get('status', '')
    date_filter = request.GET.get('date', '')

    qs = Order.objects.select_related('table').prefetch_related('items').order_by('-created_at')

    if status_filter and status_filter in dict(OrderStatus.choices):
        qs = qs.filter(status=status_filter)

    if date_filter:
        try:
            from datetime import date
            d = date.fromisoformat(date_filter)
            qs = qs.filter(created_at__date=d)
        except ValueError:
            pass

    return render(request, 'dashboard/order_list.html', {
        'orders': qs[:200],  # cap at 200 for now
        'status_filter': status_filter,
        'date_filter': date_filter,
        'status_choices': OrderStatus.choices,
    })


# ─── order detail ─────────────────────────────────────────────────────────────

@staff_member_required
def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.select_related('table').prefetch_related('items__menu_item'),
        pk=pk,
    )

    # Determine which status transitions are valid from current state
    from orders.services import VALID_STATUS_TRANSITIONS
    status_labels = dict(OrderStatus.choices)
    allowed_next = [
        {'value': s, 'label': status_labels.get(s, s)}
        for s in VALID_STATUS_TRANSITIONS.get(order.status, set())
    ]
    # Sort so cancelled always appears last
    allowed_next.sort(key=lambda x: (1 if x['value'] == 'cancelled' else 0, x['label']))

    return render(request, 'dashboard/order_detail.html', {
        'order': order,
        'allowed_next': allowed_next,
        'status_labels': status_labels,
    })


# ─── order status change ──────────────────────────────────────────────────────

@staff_member_required
@require_POST
def order_change_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    try:
        order = change_order_status(order, new_status)
        messages.success(
            request,
            f'Order {order.order_number} → {order.get_status_display()}',
        )
    except ValueError as exc:
        messages.error(request, str(exc))
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'ok': False, 'error': str(exc)}, status=400)

    # If AJAX success, return JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'ok': True,
            'status': order.status,
            'status_label': order.get_status_display(),
        })

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER', '')
    return redirect(next_url or 'dashboard:order_list')


# ─── dashboard stats API (AJAX polling) ───────────────────────────────────────

@staff_member_required
def dashboard_stats_api(request):
    """Return live dashboard stats as JSON for AJAX polling."""
    stats = _today_stats()
    return JsonResponse({
        'orders_today':  stats['orders_today'],
        'revenue_today': str(stats['revenue_today']),
        'pending':       stats['pending'],
        'confirmed':     stats['confirmed'],
        'paid':          stats['paid'],
    })


# ─── order delete ─────────────────────────────────────────────────────────────

@staff_member_required
@require_POST
def order_delete(request, pk):
    """
    Delete an order. Staff-only, POST-only, AJAX-aware.
    Releases the table if this was the last active order on it.
    Revenue recalculates automatically because _today_stats queries live DB.
    """
    order = get_object_or_404(Order.objects.select_related('table'), pk=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    order_number = order.order_number
    table = order.table

    # Release table if order was active and no other active orders remain
    was_active = order.status in (OrderStatus.PENDING, OrderStatus.CONFIRMED)
    order.delete()

    if was_active:
        from orders.services import _release_table_if_no_active_orders
        _release_table_if_no_active_orders(table)

    if is_ajax:
        stats = _today_stats()
        return JsonResponse({
            'ok': True,
            'order_number': order_number,
            'stats': {
                'orders_today':  stats['orders_today'],
                'revenue_today': str(stats['revenue_today']),
                'pending':       stats['pending'],
                'confirmed':     stats['confirmed'],
                'paid':          stats['paid'],
            },
        })

    messages.success(request, f'Order {order_number} deleted.')
    return redirect('dashboard:order_list')

ACTIVE_ORDER_STATUSES = [
    OrderStatus.PENDING,
    OrderStatus.CONFIRMED,
]


def _active_order_for_table(table):
    """Return the most recent active Order on this table, or None."""
    return (
        Order.objects.filter(table=table, status__in=ACTIVE_ORDER_STATUSES)
        .select_related('table')
        .order_by('-created_at')
        .first()
    )


def _table_counts(qs):
    counts = {s: 0 for s, _ in TableStatus.choices}
    counts['total'] = 0
    counts['inactive'] = 0
    for t in qs:
        counts['total'] += 1
        if t.is_active:
            counts[t.status] = counts.get(t.status, 0) + 1
        else:
            counts['inactive'] += 1
    return counts


@staff_member_required
def table_list(request):
    tables = (
        CafeTable.objects
        .order_by('table_number')
        .prefetch_related('orders')
    )

    # Attach active order to each table
    enriched = []
    for t in tables:
        active_order = _active_order_for_table(t)
        enriched.append({'table': t, 'active_order': active_order})

    counts = _table_counts(tables)

    return render(request, 'dashboard/table_list.html', {
        'enriched': enriched,
        'counts': counts,
        'status_choices': TableStatus.choices,
        'TableStatus': TableStatus,
    })


@staff_member_required
@require_POST
def table_change_status(request, pk):
    table = get_object_or_404(CafeTable, pk=pk)
    new_status = request.POST.get('status')
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if new_status not in dict(TableStatus.choices):
        if is_ajax:
            return JsonResponse({'ok': False, 'error': 'Invalid status.'}, status=400)
        messages.error(request, 'Invalid status.')
    else:
        # Block marking occupied table available if it has active orders
        if new_status == TableStatus.AVAILABLE and table.status == TableStatus.OCCUPIED:
            active = _active_order_for_table(table)
            if active:
                err = f'Table {table.table_number} has an active order ({active.order_number}). Complete or cancel the order first.'
                if is_ajax:
                    return JsonResponse({'ok': False, 'error': err}, status=400)
                messages.error(request, err)
                return redirect('dashboard:table_list')

        table.status = new_status
        table.save(update_fields=['status', 'updated_at'])
        if is_ajax:
            return JsonResponse({
                'ok': True,
                'status': table.status,
                'status_display': table.get_status_display(),
            })
        messages.success(request, f'Table {table.table_number} → {table.get_status_display()}')

    return redirect('dashboard:table_list')


@staff_member_required
@require_POST
def table_toggle_active(request, pk):
    table = get_object_or_404(CafeTable, pk=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    # Can't deactivate a table with an active order
    if table.is_active:
        active = _active_order_for_table(table)
        if active:
            err = f'Table {table.table_number} has an active order. Cannot deactivate.'
            if is_ajax:
                return JsonResponse({'ok': False, 'error': err}, status=400)
            messages.error(request, err)
            return redirect('dashboard:table_list')

    table.is_active = not table.is_active
    table.save(update_fields=['is_active', 'updated_at'])
    verb = 'activated' if table.is_active else 'deactivated'
    if is_ajax:
        return JsonResponse({'ok': True, 'is_active': table.is_active, 'verb': verb})
    messages.success(request, f'Table {table.table_number} {verb}.')
    return redirect('dashboard:table_list')


@staff_member_required
def table_add(request):
    if request.method == 'POST':
        try:
            number = int(request.POST.get('table_number', ''))
            capacity = int(request.POST.get('capacity', ''))
            location = request.POST.get('location', '').strip()[:100]
            status = request.POST.get('status', TableStatus.AVAILABLE)
            if number <= 0 or capacity <= 0:
                raise ValueError()
            if status not in dict(TableStatus.choices):
                status = TableStatus.AVAILABLE
        except (ValueError, TypeError):
            messages.error(request, 'Please enter valid table number and capacity.')
            return redirect('dashboard:table_list')

        if CafeTable.objects.filter(table_number=number).exists():
            messages.error(request, f'Table {number} already exists.')
            return redirect('dashboard:table_list')

        CafeTable.objects.create(
            table_number=number,
            capacity=capacity,
            location=location,
            status=status,
            is_active=True,
        )
        messages.success(request, f'Table {number} added successfully.')
        return redirect('dashboard:table_list')
    return redirect('dashboard:table_list')


@staff_member_required
def table_edit(request, pk):
    table = get_object_or_404(CafeTable, pk=pk)
    if request.method == 'POST':
        try:
            number = int(request.POST.get('table_number', ''))
            capacity = int(request.POST.get('capacity', ''))
            location = request.POST.get('location', '').strip()[:100]
            status = request.POST.get('status', table.status)
            if number <= 0 or capacity <= 0:
                raise ValueError()
            if status not in dict(TableStatus.choices):
                status = table.status
        except (ValueError, TypeError):
            messages.error(request, 'Please enter valid details.')
            return redirect('dashboard:table_list')

        # Unique number check (exclude self)
        if CafeTable.objects.filter(table_number=number).exclude(pk=pk).exists():
            messages.error(request, f'Table number {number} is already taken.')
            return redirect('dashboard:table_list')

        # Block setting occupied table to available if active order exists
        if status == TableStatus.AVAILABLE and table.status == TableStatus.OCCUPIED:
            active = _active_order_for_table(table)
            if active:
                messages.error(
                    request,
                    f'Table {table.table_number} has an active order ({active.order_number}). '
                    'Complete or cancel the order before marking it available.'
                )
                return redirect('dashboard:table_list')

        table.table_number = number
        table.capacity = capacity
        table.location = location
        table.status = status
        table.save(update_fields=['table_number', 'capacity', 'location', 'status', 'updated_at'])
        messages.success(request, f'Table {table.table_number} updated.')
    return redirect('dashboard:table_list')


@staff_member_required
@require_POST
def table_delete(request, pk):
    table = get_object_or_404(CafeTable, pk=pk)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    # Safety checks
    active = _active_order_for_table(table)
    if active:
        err = f'Cannot delete Table {table.table_number}: it has an active order ({active.order_number}).'
        if is_ajax:
            return JsonResponse({'ok': False, 'error': err}, status=400)
        messages.error(request, err)
        return redirect('dashboard:table_list')

    if table.status == TableStatus.OCCUPIED:
        err = f'Cannot delete Table {table.table_number}: it is currently occupied.'
        if is_ajax:
            return JsonResponse({'ok': False, 'error': err}, status=400)
        messages.error(request, err)
        return redirect('dashboard:table_list')

    number = table.table_number
    try:
        table.delete()
    except Exception:
        err = f'Table {number} cannot be deleted — it has order history. Deactivate it instead.'
        if is_ajax:
            return JsonResponse({'ok': False, 'error': err}, status=400)
        messages.error(request, err)
        return redirect('dashboard:table_list')

    if is_ajax:
        return JsonResponse({'ok': True})
    messages.success(request, f'Table {number} deleted.')
    return redirect('dashboard:table_list')


# ─── menu management ─────────────────────────────────────────────────────────

@staff_member_required
def menu_manage(request):
    categories = MenuCategory.objects.prefetch_related('menu_items').order_by('display_order', 'name')
    return render(request, 'dashboard/menu_manage.html', {'categories': categories})


@staff_member_required
@require_POST
def menu_item_toggle(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    item.is_available = not item.is_available
    item.save(update_fields=['is_available', 'updated_at'])
    status = 'available' if item.is_available else 'unavailable'
    messages.success(request, f'{item.name} marked as {status}.')
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'ok': True, 'is_available': item.is_available})
    return redirect('dashboard:menu_manage')


# ─── bill reprint ─────────────────────────────────────────────────────────────

@staff_member_required
def staff_bill(request, pk):
    """Staff-accessible printable bill."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__menu_item').select_related('table'),
        pk=pk,
    )
    return render(request, 'orders/bill.html', {'order': order, 'staff_view': True})
