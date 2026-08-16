# Coffee World — Project File & Folder Structure

> Project root: `d:\TheCoffeeWorld\`
> `myenv/` (virtual environment) and all `__pycache__/` folders are excluded from this listing.

---

```
TheCoffeeWorld/                          ← Project root
│
├── manage.py                            ← Django management entry point
├── requirements.txt                     ← Python dependencies (Django, Pillow)
├── db.sqlite3                           ← SQLite database (development only)
├── PROJECT_DOCUMENTATION.md            ← Full project documentation
├── PROJECT_STRUCTURE.md                 ← This file
│
├── ── LEGACY / SCRATCH FILES ──────────────────────────────────────
│   ├── _check_db.py                     ← One-off DB inspection script
│   ├── _setup_tables.py                 ← One-off table setup script
│   ├── final_verification.py            ← Old verification script
│   ├── verify_project.py                ← Old template verification script
│   ├── test_auth.py                     ← Old auth test script
│   ├── test_complete_system.py          ← Old system test script
│   ├── test_homepage_navbar_final.py    ← Old navbar test script
│   ├── test_navbar_menu.py              ← Old navbar test script
│   ├── test_navbar_render.py            ← Old navbar test script
│   ├── test_navbar_states.py            ← Old navbar test script
│   ├── test_which_template.py           ← Old template debug script
│   ├── README_STAFF_LOGIN.md            ← Old documentation (superseded)
│   └── STEP3_FRONTEND_SUMMARY.txt       ← Old implementation notes
│
│
├── TheCoffeeWorld/                      ← Django project config package
│   ├── __init__.py
│   ├── settings.py                      ← All settings (dev + prod via env vars)
│   ├── urls.py                          ← Root URL configuration
│   ├── asgi.py                          ← ASGI entry point
│   └── wsgi.py                          ← WSGI entry point
│
│
├── accounts/                            ← Authentication app
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py                        ← (empty — uses Django built-in User)
│   ├── urls.py                          ← /accounts/login/, /logout/, /staff-login/
│   ├── views.py                         ← staff_login, staff_logout
│   └── migrations/
│       └── __init__.py
│
│
├── core/                                ← Public-facing homepage & newsletter
│   ├── __init__.py
│   ├── admin.py                         ← NewsletterSubscriber in admin
│   ├── apps.py
│   ├── models.py                        ← NewsletterSubscriber model
│   ├── urls.py                          ← / (home), /newsletter/
│   ├── utils.py                         ← get_tax_rate(), format_npr()
│   ├── views.py                         ← home(), newsletter_signup()
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css                ← Core app CSS (legacy, not active)
│   │   └── js/
│   │       └── script.js                ← Core app JS (legacy, not active)
│   └── templates/
│       └── test_auth.html               ← Debug template (URL route removed)
│
│
├── menu/                                ← Menu categories and items
│   ├── __init__.py
│   ├── admin.py                         ← MenuCategory, MenuItem in admin
│   ├── apps.py
│   ├── models.py                        ← MenuCategory, MenuItem models
│   ├── urls.py                          ← /menu/
│   ├── utils.py                         ← get_active_categories(), get_available_menu_items()
│   ├── views.py                         ← Public menu page
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   ├── management/
│   │   ├── __init__.py
│   │   └── commands/
│   │       ├── __init__.py
│   │       ├── load_real_menu.py        ← Loads real Coffee World menu (idempotent)
│   │       └── seed_menu.py             ← Original seed command (dev data)
│   └── templatetags/
│       ├── __init__.py
│       └── menu_extras.py               ← item_image_url, category_image_url filters
│
│
├── tables/                              ← Cafe table model and management
│   ├── __init__.py
│   ├── admin.py                         ← CafeTable in admin
│   ├── apps.py
│   ├── models.py                        ← CafeTable, TableStatus models
│   ├── views.py                         ← (empty placeholder)
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   └── management/
│       ├── __init__.py
│       └── commands/
│           ├── __init__.py
│           └── seed_tables.py           ← Seeds sample tables for development
│
│
├── orders/                              ← Staff ordering: cart, checkout, billing
│   ├── __init__.py
│   ├── admin.py                         ← Order, OrderItem in admin
│   ├── apps.py
│   ├── forms.py                         ← CheckoutForm
│   ├── models.py                        ← Order, OrderItem, OrderStatus models
│   ├── services.py                      ← Business logic: create_order, change_order_status, VAT
│   ├── urls.py                          ← /order/table/, /order/order/, /order/checkout/, cart API
│   ├── views.py                         ← All ordering views + AJAX cart endpoints
│   └── migrations/
│       ├── __init__.py
│       └── 0001_initial.py
│
│
├── dashboard/                           ← Staff management dashboard
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py                        ← (empty — uses Order, CafeTable, MenuItem)
│   ├── urls.py                          ← All /staff/ routes
│   ├── views.py                         ← Dashboard, orders, tables, menu, stats API
│   └── migrations/
│       └── __init__.py
│
│
├── templates/                           ← All HTML templates (DIRS loader — takes priority)
│   ├── base_staff.html                  ← Base layout for all dashboard pages (sidebar, topbar)
│   ├── coffeeworld.html                 ← Homepage (rendered by core/views.py)
│   ├── menu.html                        ← Public menu page (rendered by menu/views.py)
│   │
│   ├── registration/
│   │   ├── login.html                   ← Django built-in login (used by /accounts/login/)
│   │   └── staff_login.html             ← Custom staff login form (/staff/login/, /accounts/staff-login/)
│   │
│   ├── orders/
│   │   ├── select_table.html            ← Table selection grid for ordering
│   │   ├── menu_order.html              ← Menu + live AJAX cart (main ordering page)
│   │   ├── cart.html                    ← Cart summary page (pre-checkout)
│   │   ├── checkout.html                ← Customer name + order confirmation form
│   │   ├── confirmation.html            ← Order placed success (View Order, Print Bill, New Order)
│   │   └── bill.html                    ← Thermal-style printable receipt
│   │
│   └── dashboard/
│       ├── home.html                    ← Dashboard: kanban, stats, tables, revenue chart
│       ├── order_list.html              ← All orders table with filter + inline actions + delete
│       ├── order_detail.html            ← Single order: items, totals, status change, delete
│       ├── table_list.html              ← Table management cards
│       └── menu_manage.html             ← Menu item availability toggles
│
│
├── static/                              ← Project-level static files
│   ├── css/
│   │   └── print.css                    ← Print stylesheet
│   ├── images/                          ← (empty — images served from media/ or external CDN)
│   └── js/                              ← (empty — all JS is inline in templates)
│
│
└── media/                               ← User-uploaded files (runtime)
    ├── categories/
    │   ├── bakery.webp
    │   └── brownie.jpeg
    └── menu_items/
        └── donot.jpeg
```

---

## URL Map

| URL Prefix | App / Config | Description |
|---|---|---|
| `/` | `core` | Homepage |
| `/menu/` | `menu` | Public menu |
| `/accounts/` | `accounts` | Login, logout, staff-login |
| `/order/` | `orders` | Table select, ordering, cart, checkout, billing |
| `/staff/` | `dashboard` | Staff dashboard, orders, tables, menu management |
| `/admin/` | Django admin | Superuser admin panel |

---

## Key Files at a Glance

| File | Purpose |
|---|---|
| `TheCoffeeWorld/settings.py` | All configuration — env vars, DB, security |
| `TheCoffeeWorld/urls.py` | Root URL dispatcher |
| `orders/services.py` | Core business logic — order creation, status transitions, VAT, table release |
| `orders/models.py` | `Order`, `OrderItem`, `OrderStatus` |
| `tables/models.py` | `CafeTable`, `TableStatus` |
| `menu/models.py` | `MenuCategory`, `MenuItem` |
| `dashboard/views.py` | All staff dashboard views + stats API + table/menu/order management |
| `orders/views.py` | Ordering flow views + AJAX cart endpoints |
| `templates/coffeeworld.html` | Main public homepage (~1500 lines, all-in-one) |
| `templates/orders/menu_order.html` | Staff ordering page with live AJAX cart |
| `templates/base_staff.html` | Shared sidebar layout for all dashboard pages |
| `requirements.txt` | `Django==6.1`, `Pillow==12.3.0` |
| `menu/management/commands/load_real_menu.py` | Loads the real café menu (idempotent, run after migrate) |
