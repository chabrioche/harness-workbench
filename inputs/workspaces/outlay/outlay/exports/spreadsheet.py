"""A month as a CSV file with semicolons and decimal commas."""

import csv

from .. import money
from .files import target


def write(settings, month, expenses):
    path = target(settings, month, "spreadsheet.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";", lineterminator="\n")
        writer.writerow(["date", "category", "label", "amount"])
        for expense in expenses:
            writer.writerow([expense.day, expense.category, expense.label, money.show(expense.cents).replace(".", ",")])
    return path
