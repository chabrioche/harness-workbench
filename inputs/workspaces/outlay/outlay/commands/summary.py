from pathlib import Path

from .. import dates
from ..errors import OutlayError
from ..reports.summary import format_summary
from ..services.totals import by_category
from ..storage import expenses


def add_to(commands):
    parser = commands.add_parser("summary", help="write the total of each category for a month", allow_abbrev=False)
    parser.add_argument("month", type=str, help="month to add up, such as 2026-11")
    parser.add_argument("--out", help="file in which the summary is written")
    parser.set_defaults(run=run)


def run(args, settings, db):
    month = dates.month(args.month)
    found = expenses.of_period(db, month)
    if not found:
        raise OutlayError(f"There is no expense in {month}. Import the files of the banks first.")
    path = Path(args.out) if args.out else settings.reports / f"{month}-summary.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(format_summary(by_category(found)), encoding="utf-8")
    print(f"Summary written to {path}")
