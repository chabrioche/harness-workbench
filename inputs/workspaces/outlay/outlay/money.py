"""Amounts are integers, in cents: they add up without rounding."""

import re

from .errors import OutlayError

SPACES = str.maketrans("", "", " \u00a0\u202f")


def parse(text):
    """Reads "38.20", "-38,20", "1 234,56" or "1.234,56"."""
    cleaned = text.translate(SPACES)
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    match = re.fullmatch(r"([+-]?)(\d+)(?:\.(\d{1,2}))?", cleaned)
    if not match:
        raise OutlayError(f"{text!r} is not an amount.")
    sign, whole, cents = match.groups()
    value = int(whole) * 100 + int((cents or "").ljust(2, "0"))
    return -value if sign == "-" else value


def show(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02}"
