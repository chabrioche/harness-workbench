from .. import dates
from ..errors import OutlayError
from ..storage import closings, expenses


def add_to(commands):
    parser = commands.add_parser("close", help="refuse any new expense in a month", allow_abbrev=False)
    parser.add_argument("month", help="month to close, such as 2026-11")
    parser.set_defaults(run=run)


def run(args, settings, db):
    month = dates.month(args.month)
    if closings.is_closed(db, month):
        raise OutlayError(f"{month} is already closed.")
    if not expenses.of_period(db, month):
        raise OutlayError(f"There is no expense in {month}: nothing to close.")
    closings.close(db, month)
    print(f"{month} is closed")
