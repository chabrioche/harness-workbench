"""The monthly budget of each category, from a CSV file with the columns category and amount."""

import csv

from .. import money
from ..errors import OutlayError


def read_budgets(path):
    """The budgets in cents, by category."""
    try:
        with open(path, newline="", encoding="utf-8") as file:
            return {row["category"].strip(): money.parse(row["amount"]) for row in csv.DictReader(file)}
    except FileNotFoundError:
        raise OutlayError(f"{path} is missing.") from None
