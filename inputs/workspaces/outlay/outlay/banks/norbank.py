"""Norbank, the main account. A payment is negative in its files, and a refund positive."""

from .. import dates, money
from ..models import Expense
from .table import line, rows

NAME = "norbank"


def matches(first_line):
    return first_line == "Date;Libellé;Montant;Référence"


def read(text, source):
    found = []
    for number, row in rows(text, ";"):
        with line(source, number):
            found.append(Expense(
                day=dates.day(row["Date"], "%d/%m/%Y"),
                label=row["Libellé"].strip(),
                cents=-money.parse(row["Montant"]),
                bank=NAME,
                reference=row["Référence"].strip(),
            ))
    return found
