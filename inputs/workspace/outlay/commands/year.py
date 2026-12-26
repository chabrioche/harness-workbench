from .. import dates
from ..errors import OutlayError
from ..reports.yearly import format_year
from ..services.totals import by_category_and_month
from ..storage import expenses


def add_to(commands):
    parser = commands.add_parser("year", help="show the total of each category for each month", allow_abbrev=False)
    parser.add_argument("year", help="year to add up, such as 2026")
    parser.set_defaults(run=run)


def run(args, settings, db):
    year = dates.year(args.year)
    found = expenses.of_period(db, year)
    if not found:
        raise OutlayError(f"There is no expense in {year}.")
    print(format_year(by_category_and_month(found), settings.vat_rate), end="")
