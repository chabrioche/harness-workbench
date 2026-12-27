from ..reports.table import align
from ..storage import closings, expenses, imports


def add_to(commands):
    parser = commands.add_parser("status", help="show what the database contains", allow_abbrev=False)
    parser.set_defaults(run=run)


def run(args, settings, db):
    months = expenses.months(db)
    if not months:
        print("The database is empty")
        return
    print(align([[month, str(count), "closed" if closings.is_closed(db, month) else "open"]
                 for month, count in months]), end="")
    if last := imports.last(db):
        print(f"Last import: {last['file']}, on {last['imported_on']}")
