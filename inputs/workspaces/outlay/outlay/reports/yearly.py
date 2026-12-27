from .. import money
from ..services import vat
from .table import align


def format_year(totals, vat_rate):
    """A table with a line per category and a column per month, then the VAT that the year includes."""
    months = sorted({month for by_month in totals.values() for month in by_month})
    rows = [["", *months, "year"]]
    for category, by_month in sorted(totals.items()):
        amounts = [by_month.get(month, 0) for month in months]
        rows.append([category, *map(money.show, [*amounts, sum(amounts)])])
    sums = [sum(by_month.get(month, 0) for by_month in totals.values()) for month in months]
    rows.append(["total", *map(money.show, [*sums, sum(sums)])])
    return align(rows) + f"\nVAT included: {money.show(vat.included(sum(sums), vat_rate))}\n"
