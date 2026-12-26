"""Postalis, the account of the shop. Three lines come before the header, and no line has a reference."""

from .. import dates, money
from ..models import Expense
from .table import line, rows

NAME = "postalis"
BEFORE_HEADER = 3


def matches(first_line):
    return first_line.startswith("Compte Postalis")


def read(text, source):
    found = []
    for number, row in rows(text, ";", skip=BEFORE_HEADER):
        with line(source, number):
            refund = row["Crédit"].strip()
            found.append(Expense(
                day=dates.day(row["Date"], "%d/%m/%Y"),
                label=row["Libellé"].strip(),
                cents=-money.parse(refund) if refund else money.parse(row["Débit"]),
                bank=NAME,
            ))
    return found
