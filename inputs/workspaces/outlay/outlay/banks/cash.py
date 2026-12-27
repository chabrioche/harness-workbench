"""What is paid in cash. Sophie types these files, so they already have the categories."""

from .. import dates, money
from ..models import Expense
from .table import line, rows

NAME = "cash"


def matches(first_line):
    return first_line == "date,category,label,amount"


def read(text, source):
    found = []
    for number, row in rows(text, ","):
        with line(source, number):
            found.append(Expense(
                day=dates.day(row["date"]),
                label=row["label"].strip(),
                cents=money.parse(row["amount"]),
                bank=NAME,
                category=row["category"].strip(),
            ))
    return found
