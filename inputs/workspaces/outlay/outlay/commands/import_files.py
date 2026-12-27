from ..services.importing import import_file
from ..services.rules import read_rules


def add_to(commands):
    parser = commands.add_parser("import", help="add the expenses of bank files", allow_abbrev=False)
    parser.add_argument("files", nargs="+", metavar="FILE", help="file of a bank, or of cash payments")
    parser.set_defaults(run=run)


def run(args, settings, db):
    rules = read_rules(settings.data / "rules.csv")
    for path in args.files:
        result = import_file(db, path, rules)
        print(f"{path}: {result.added} added, {result.known} already known")
