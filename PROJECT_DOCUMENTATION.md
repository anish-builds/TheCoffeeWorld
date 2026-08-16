# Coffee World — Project Documentation

## Overview

Coffee World is a Django-based point-of-sale and ordering system for a café in Kalinageshwor, Kathmandu. It provides a public-facing website with menu display, and a complete staff ordering and management system.

---

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Django 6.1 (Python 3.13) |
| Database (dev) | SQLite |
| Database (prod) | PostgreSQL (env-configured) |
| Image handling | Pillow 12.3.0 |
| Frontend | Vanilla HTML/CSS/JS — no frameworks |
| Fonts | Google Fonts (Playfair Display, Jost) |
| Auth | Django built-in auth + custom staff checks |

---

## Main Features

**Public site (`/`)**
- Homepage with hero, menu preview, about, gallery, testimonials, newsletter, location, contact
- Full menu page (`/menu/`) with category filter
- Responsive design (desktop, tablet, mobile)

**Staff ordering system (`/order/`)**
- Table selection → Menu order with live cart → Checkout → Confirmation
- Session-based AJAX cart (add, update, remove, quantity sync)
- VAT (13%) calculated server-side
- Staff-only: requires `is_authenticated` and `is_staff`

**Staff dashboard (`/staff/`)**
- Today's stats: orders, pending, confirmed, paid, revenue
- Kanban: Pending orders → Confirm; Confirmed orders → Mark Paid
- Order list with filter by status/date, inline quick-actions
- Order detail with full item breakdown, status change, delete
- Table management: add, edit, status, activate/deactivate, delete
- Menu management: toggle item availability
- Revenue from live DB aggregates — auto-updates on order deletion
- AJAX polling every 30s for live stat updates

---

## User Roles

| Role | Access |
|---|---|
| Anonymous visitor | Public site, menu page only |
| Authenticated non-staff | Nothing beyond public site |
| Staff (`is_staff=True`) | All ordering, cart, checkout, full dashboard |
| Superuser | Same as staff + Django Admin |

---

## Important Routes

### Public
| URL | Description |
|---|---|
| `/` | Homepage |
| `/menu/` | Full menu |
| `/staff/login/` | Staff login (alias) |
| `/accounts/staff-login/` | Staff login (canonical) |
| `/accounts/logout/` | Logout |

### Ordering (staff only)
| URL | Description |
|---|---|
| `/order/table/` | Table selection |
| `/order/order/` | Menu + live cart |
| `/order/checkout/` | Customer name + confirm |
| `/order/confirmation/<pk>/` | Order confirmation |
| `/order/bill/<pk>/` | Printable thermal bill |
| `/order/cart/add/` | AJAX: add item |
| `/order/cart/update/` | AJAX: set quantity |
| `/order/cart/remove/` | AJAX: remove item |

### Staff dashboard
| URL | Description |
|---|---|
| `/staff/` | Dashboard home (kanban + tables + revenue) |
| `/staff/orders/` | All orders with filter |
| `/staff/orders/<pk>/` | Order detail |
| `/staff/orders/<pk>/status/` | AJAX status change |
| `/staff/orders/<pk>/delete/` | AJAX delete order |
| `/staff/orders/<pk>/bill/` | Staff bill reprint |
| `/staff/tables/` | Table management |
| `/staff/menu/` | Menu item toggle |
| `/staff/stats/` | AJAX stats JSON |

### Admin
| URL | Description |
|---|---|
| `/admin/` | Django admin (superuser) |

---

## Order Workflow

```
Table Selection → Menu + Cart → Checkout → PENDING
                                              ↓
                                          CONFIRMED  (staff confirms)
                                              ↓
                                            PAID      (staff collects payment)
                                              ↓
                                       Table released → AVAILABLE
```

- CANCELLED can be applied at PENDING or CONFIRMED
- Deleting any order releases the table if it was active
- Revenue is the live sum of all PAID order totals for today

---

## Table Management

```
AVAILABLE → (order created) → OCCUPIED → (order PAID/CANCELLED) → AVAILABLE
```

Other statuses: RESERVED, MAINTENANCE (set manually by staff).
Tables with active orders cannot be deleted or deactivated.

---

## Database / Models Overview

| App | Model | Key fields |
|---|---|---|
| `menu` | `MenuCategory` | name, slug, display_order, is_active |
| `menu` | `MenuItem` | category(FK), name, price, is_available, is_featured |
| `tables` | `CafeTable` | table_number, capacity, status, location, is_active |
| `orders` | `Order` | order_number, table(FK), customer_name, status, subtotal, tax, total |
| `orders` | `OrderItem` | order(FK), menu_item(FK), quantity, unit_price, subtotal |
| `core` | `NewsletterSubscriber` | email, is_active |

---

## Installation & Setup

### Prerequisites
- Python 3.11+
- pip

### Steps

```bash
# 1. Clone the repository
git clone <repo-url>
cd TheCoffeeWorld

# 2. Create and activate virtual environment
python -m venv myenv
myenv\Scripts\activate        # Windows
source myenv/bin/activate    # Linux/Mac

# 3. Install dependencies
pip install -r requirements.txt

# 4. Apply migrations
python manage.py migrate

# 5. Create a staff user
python manage.py createsuperuser

# 6. Load the real menu data
python manage.py load_real_menu

# 7. Run the development server
python manage.py runserver
```

---

## Environment Variables

Set these in the environment or a `.env` file (loaded manually — no django-environ used):

| Variable | Default | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | insecure dev key | **Must be changed in production** |
| `DJANGO_DEBUG` | `True` | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host list |
| `DB_ENGINE` | sqlite3 | Set to `postgresql` for PostgreSQL |
| `DB_NAME` | `coffee_world` | PostgreSQL database name |
| `DB_USER` | `postgres` | PostgreSQL username |
| `DB_PASSWORD` | _(empty)_ | PostgreSQL password |
| `DB_HOST` | `localhost` | PostgreSQL host |
| `DB_PORT` | `5432` | PostgreSQL port |
| `TAX_RATE` | `0.13` | VAT rate as decimal (13% = 0.13) |
| `ORDER_NUMBER_PREFIX` | `CW` | Prefix for order numbers (e.g. CW-20260816-001) |
| `SECURE_SSL_REDIRECT` | `True` | Redirect HTTP→HTTPS in production |
| `SECURE_HSTS_SECONDS` | `31536000` | HSTS max-age (1 year) |

---

## How to Run

**Development:**
```bash
myenv\Scripts\activate
python manage.py runserver
```
Visit `http://127.0.0.1:8000/`

**Staff login:** `http://127.0.0.1:8000/staff/login/`

---

## Testing

Run the full project check:
```bash
python manage.py check
```

Run the Django deployment checklist:
```bash
python manage.py check --deploy
```
(Expected warnings in development: SECRET_KEY, DEBUG, HTTPS settings — all resolved by production env vars.)

No automated test suite is currently configured. The project has been manually verified with a comprehensive functional script covering:
- All public routes
- All authentication/permission checks
- Full ordering flow (table → cart → checkout → confirmation)
- AJAX cart (add/update/remove/qty sync)
- Order status transitions (PENDING → CONFIRMED → PAID)
- Blocked transitions (PREPARING, SERVED removed)
- Revenue calculation and update on deletion
- Order deletion with table release
- Dashboard stats API
- Menu data integrity (28 active items across 5 categories)

---

## Deployment Steps

### 1. Environment
```bash
export DJANGO_SECRET_KEY="<generate-with-python-secrets>"
export DJANGO_DEBUG=False
export DJANGO_ALLOWED_HOSTS="yourdomain.com,www.yourdomain.com"
export DB_ENGINE=postgresql
export DB_NAME=coffee_world
export DB_USER=dbuser
export DB_PASSWORD=strongpassword
export DB_HOST=localhost
```

Generate a secure secret key:
```python
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

### 2. Database
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py load_real_menu
```

### 3. Static files
```bash
python manage.py collectstatic --noinput
```
Serve `staticfiles/` via nginx or a CDN. Do not serve with Django in production.

### 4. WSGI server
Use Gunicorn:
```bash
pip install gunicorn
gunicorn TheCoffeeWorld.wsgi:application --bind 0.0.0.0:8000
```

### 5. Reverse proxy (nginx example)
```nginx
server {
    listen 443 ssl;
    server_name yourdomain.com;

    location /static/ { alias /path/to/staticfiles/; }
    location /media/  { alias /path/to/media/; }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## Security Configuration

### What's already in place
- CSRF protection on all POST forms and AJAX calls (via `X-CSRFToken` header)
- All staff actions require `is_staff=True` — checked at the view level (not just template)
- All dashboard/ordering URLs protected with `@staff_member_required` or custom `staff_required` decorator
- Session-based cart — no client-trusted prices; all totals computed server-side from DB
- Order prices are snapshots taken at order creation (no price manipulation possible post-order)
- PostgreSQL parameterised queries via Django ORM — no raw SQL injection vectors
- `X_FRAME_OPTIONS = 'DENY'` in production
- `SECURE_CONTENT_TYPE_NOSNIFF` in production
- Secure cookies (CSRF + session) in production
- HSTS enabled in production

### What must be done before going live
1. **Set `DJANGO_SECRET_KEY`** to a long random value (≥50 chars)
2. **Set `DJANGO_DEBUG=False`**
3. **Set `DJANGO_ALLOWED_HOSTS`** to your actual domain
4. **Use HTTPS** — set up SSL certificate (Let's Encrypt recommended)
5. **Serve static files via nginx** — never via Django in production
6. **Use PostgreSQL** — not SQLite
7. **Restrict Django Admin** (`/admin/`) to specific IPs via nginx if possible

### What could not be auto-verified
- No penetration testing was performed
- Email/SMTP (newsletter) is not implemented — `NewsletterSubscriber` stores emails but no sending logic exists
- Rate limiting on login endpoint not implemented (consider `django-axes` or nginx rate limiting)
- No two-factor authentication on staff accounts

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `TemplateDoesNotExist` | Check `TEMPLATES['DIRS']` points to `BASE_DIR / 'templates'`; `APP_DIRS=True` |
| Cart shows Rs. 0 | Ensure session middleware is before message middleware in `MIDDLEWARE` |
| Staff login redirects loop | Check `LOGIN_URL = 'login'` in settings; staff_login URL must resolve |
| Table stays OCCUPIED after payment | Fixed — `change_order_status` saves order before calling `_release_table_if_no_active_orders` |
| Revenue not updating | Revenue is a live DB aggregate — verify the order status is `paid` in DB |
| Static files missing in production | Run `python manage.py collectstatic` and configure nginx to serve `STATIC_ROOT` |
| `media/` images not loading | Set `MEDIA_ROOT` and configure nginx to serve `/media/` path |
| `django-insecure-` warning | Generate a new `SECRET_KEY` and set via environment variable |

---

## Final Deployment Checklist

- [ ] `DJANGO_SECRET_KEY` set to a new secure random value
- [ ] `DJANGO_DEBUG=False`
- [ ] `DJANGO_ALLOWED_HOSTS` set to production domain
- [ ] PostgreSQL database configured and migrated
- [ ] `python manage.py migrate` run
- [ ] `python manage.py createsuperuser` run
- [ ] `python manage.py load_real_menu` run (if fresh DB)
- [ ] `python manage.py collectstatic` run
- [ ] Static files served via nginx (not Django)
- [ ] HTTPS certificate installed
- [ ] `python manage.py check --deploy` shows no errors
- [ ] Staff user created and login tested
- [ ] One full order placed and paid end-to-end
- [ ] Backups configured for database and media files
