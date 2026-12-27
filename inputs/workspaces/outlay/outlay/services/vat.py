"""The VAT that is included in an amount."""


def included(cents, rate):
    """The VAT in cents, rounded to the nearest one. The VAT of a refund is negative."""
    value = float(abs(cents)) * rate / (100 + rate)
    rounded = int(value + 0.5)
    return -rounded if cents < 0 else rounded
