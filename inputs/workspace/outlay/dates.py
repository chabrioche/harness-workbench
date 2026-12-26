"""Days are written 2026-11-05, and months 2026-11: they sort as text."""

import re
from datetime import datetime

from .errors import OutlayError


def day(text, pattern="%Y-%m-%d"):
    try:
        return datetime.strptime(text.strip(), pattern).date().isoformat()
    except ValueError:
        raise OutlayError(f"{text!r} is not a date.") from None


def month(text):
    """Checks the month that the user typed."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", text):
        raise OutlayError(f"{text!r} is not a month. Write it like 2026-11.")
    return text


def year(text):
    if not re.fullmatch(r"\d{4}", text):
        raise OutlayError(f"{text!r} is not a year. Write it like 2026.")
    return text


def month_of(day_text):
    return day_text[:7]
