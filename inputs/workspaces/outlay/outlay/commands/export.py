from .. import dates
from ..errors import OutlayError
from ..exports import archive, spreadsheet
from ..storage import closings, expenses

KINDS = {"spreadsheet": spreadsheet, "archive": archive}


def add_to(commands):
    parser = commands.add_parser("export", help="write the expenses of a month for another program",
                                 allow_abbrev=False)
    parser.add_argument("kind", choices=sorted(KINDS), help="what the file is for")
    parser.add_argument("month", help="month to export, such as 2026-11")
    parser.set_defaults(run=run)


def run(args, settings, db):
    month = dates.month(args.month)
    found = expenses.of_period(db, month)
    if not found:
        raise OutlayError(f"There is no expense in {month}.")
    if args.kind == "archive" and not closings.is_closed(db, month):
        raise OutlayError(f"{month} is not closed: an archive must not change any more.")
    print(f"Export written to {KINDS[args.kind].write(settings, month, found)}")
