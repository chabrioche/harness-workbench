"""Finds the category of an expense from its label, with the rules of data/rules.csv."""

import csv

from ..errors import OutlayError
from ..models import Rule

OTHER = "other"


def read_rules(path):
    try:
        with open(path, newline="", encoding="utf-8") as file:
            return [Rule(row["text"].strip(), row["category"].strip()) for row in csv.DictReader(file)]
    except FileNotFoundError:
        raise OutlayError(f"{path} is missing: it gives the category of each label.") from None


def category_of(label, rules):
    """The first rule that matches wins, so the most precise ones come first in the file."""
    for rule in rules:
        if rule.text.casefold() in label.casefold():
            return rule.category
    return OTHER
