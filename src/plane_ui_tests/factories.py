import secrets
from datetime import date, timedelta


def unique_name(prefix: str) -> str:
    return f"{prefix} {secrets.token_hex(3).upper()}"


def stable_dates() -> tuple[date, date]:
    today = date.today()
    return today - timedelta(days=365), today + timedelta(days=365)
