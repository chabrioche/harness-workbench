"""What the files of the banks have in common: columns, and errors that name the line."""

import csv
from contextlib import contextmanager

from ..errors import OutlayError


def rows(text, delimiter, skip=0):
    """The number and the columns of each line, after the header. Empty lines are left out."""
    lines = text.splitlines()[skip:]
    for number, row in enumerate(csv.DictReader(lines, delimiter=delimiter), skip + 2):
        yield number, row


@contextmanager
def line(source, number):
    """Adds the file and the line to an error."""
    try:
        yield
    except OutlayError as error:
        raise OutlayError(f"{source}, line {number}: {error}") from None
