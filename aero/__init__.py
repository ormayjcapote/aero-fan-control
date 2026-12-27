"""Aero — Apple-inspired Fan & Thermal Control for CachyOS Linux."""

from urllib.parse import urlencode

__app_name__ = "Aero"
__app_id__ = "org.cachyos.aero"
__version__ = "1.1.0"

DEVELOPER_PAYPAL_EMAIL = "ormayjcapote@gmail.com"


def build_paypal_donate_url(amount_usd: int | None = None) -> str:
    """Build a direct PayPal donation URL for the developer account."""
    params = {
        "business": DEVELOPER_PAYPAL_EMAIL,
        "currency_code": "USD",
        "item_name": "Donación a Aero Fan Control para CachyOS Linux",
    }
    if amount_usd is not None and amount_usd > 0:
        params["amount"] = str(int(amount_usd))
    return f"https://www.paypal.com/donate/?{urlencode(params)}"

