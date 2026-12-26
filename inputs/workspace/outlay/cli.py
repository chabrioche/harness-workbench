"""Reads the command line, and shows the errors that the user can solve."""

import argparse
import sys
from contextlib import closing

from . import __version__, config
from .commands import close, export, import_files, rules, search, status, summary, year
from .errors import OutlayError
from .storage import database

COMMANDS = (import_files, summary, year, search, rules, export, close, status)


def build_parser():
    parser = argparse.ArgumentParser(prog="outlay", description="Keeps the expenses of the workshop.",
                                     allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"outlay {__version__}")
    parser.add_argument("--config", default="outlay.toml", help="file of the settings")
    parser.add_argument("--db", help="database to use instead of the one of the settings")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for command in COMMANDS:
        command.add_to(commands)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        settings = config.load(args.config)
        with closing(database.connect(args.db or settings.database)) as db:
            args.run(args, settings, db)
    except OutlayError as error:
        print(f"outlay: {error}", file=sys.stderr)
        return 1
    return 0
