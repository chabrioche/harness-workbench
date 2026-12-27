"""Crelia, the two payment cards. A payment is in the column debit, and a refund in the column credit."""

from .. import dates, money
from ..models import Expense
from .table import line, rows

NAME = "crelia"


def matches(first_line):
    return first_line == "date,merchant,debit,credit,operation"


def read(text, source):
    found = []
    for number, row in rows(text, ","):
        with line(source, number):
            cents = -money.parse(row["credit"]) if row["credit"] else money.parse(row["debit"])
            found.append(Expense(
                day=dates.day(row["date"]),
                label=row["merchant"].strip(),
                cents=cents,
                bank=NAME,
                reference=row["operation"].strip(),
            ))
    return found
