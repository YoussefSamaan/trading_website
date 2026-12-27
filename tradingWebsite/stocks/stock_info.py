from math import isfinite
from decouple import config

from django.conf import settings

SAMPLE = {"AAPL": 192.45, "MSFT": 421.10, "NVDA": 116.50, "AMZN": 185.25, "GOOG": 174.30}


def get_current_stock_price(symbol, day=0):
    if settings.LOCAL_DEMO:
        if symbol not in SAMPLE:
            return None
        from math import sin
        from random import Random
        # Reproducible simulated quotes. No ticker history is stored.
        phase = list(SAMPLE).index(symbol)
        move = .035*sin(day*.42) + .04*sin(day*.71 + phase) + Random(f"{symbol}:{day}").uniform(-.02, .02)
        return round(SAMPLE[symbol] * (1 + move), 2) if day else SAMPLE[symbol]
    import requests

    try:
        response = requests.get("https://finnhub.io/api/v1/quote", params={"symbol": symbol},
                                headers={"X-Finnhub-Token": config("API_KEY")}, timeout=5)
        response.raise_for_status()
        price = response.json()["c"]
        if price and isfinite(price) and price > 0:
            return round(price, 2) or None
    except (requests.RequestException, KeyError, ValueError, TypeError):
        return None
