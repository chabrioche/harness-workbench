from .. import money
from ..reports.table import align
from ..storage import expenses


def add_to(commands):
    parser = commands.add_parser("search", help="show the expenses whose label contains a text", allow_abbrev=False)
    parser.add_argument("text", help="text to look for, in capitals or not")
    parser.set_defaults(run=run)


def run(args, settings, db):
    found = expenses.containing(db, args.text)
    if not found:
        print("No expense found")
        return
    rows = [[f"{expense.day}  {expense.label}", expense.category, money.show(expense.cents)] for expense in found]
    print(align(rows), end="")
