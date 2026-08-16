"""Shared utilities for Coffee World."""

from decimal import Decimal

from django.conf import settings


def get_tax_rate() -> Decimal:
    """Return configured tax rate as a decimal fraction (e.g. 0.13 for 13%)."""
    return Decimal(str(getattr(settings, 'TAX_RATE', '0.13')))


def format_npr(amount) -> str:
    """Format a monetary amount in Nepalese Rupees."""
    return f'Rs. {amount:,.2f}'
