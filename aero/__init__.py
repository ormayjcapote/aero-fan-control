"""Aero — Apple-inspired Fan & Thermal Control for CachyOS Linux."""

from urllib.parse import urlencode

__app_name__ = "Aero"
__app_id__ = "org.cachyos.aero"
__version__ = "1.2.1"

DEVELOPER_PAYPAL_EMAIL = "ormayjcapote@gmail.com"


def build_paypal_donate_url(amount_usd: int | None = None, lang: str = "es") -> str:
    """Build a direct PayPal donation URL for the developer account."""
    item_name = (
        "Donation to Aero Fan Control for CachyOS Linux"
        if lang == "en"
        else "Donación a Aero Fan Control para CachyOS Linux"
    )
    params = {
        "business": DEVELOPER_PAYPAL_EMAIL,
        "currency_code": "USD",
        "item_name": item_name,
    }
    if amount_usd is not None and amount_usd > 0:
        params["amount"] = str(int(amount_usd))
    return f"https://www.paypal.com/donate/?{urlencode(params)}"

