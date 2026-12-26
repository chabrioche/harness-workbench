from ..reports.table import align
from ..storage import expenses


def add_to(commands):
    parser = commands.add_parser("rules", help="show the labels that no rule of data/rules.csv knows",
                                 allow_abbrev=False)
    parser.set_defaults(run=run)


def run(args, settings, db):
    found = expenses.without_rule(db)
    if not found:
        print("Every label has a rule")
        return
    print(align([[label, str(count)] for label, count in found]), end="")
