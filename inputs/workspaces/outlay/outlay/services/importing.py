"""Brings the files of the banks into the database. The same file can be imported twice."""

import hashlib
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from .. import banks, dates
from ..errors import OutlayError
from ..storage import closings, expenses, imports
from .rules import category_of


@dataclass(frozen=True)
class Result:
    added: int
    known: int


def import_file(db, path, rules):
    """Adds the new expenses of a file, all of them or none."""
    found = banks.read(path)
    for month in sorted({dates.month_of(expense.day) for expense in found}):
        if closings.is_closed(db, month):
            raise OutlayError(f"{path}: {month} is closed.")
    added = 0
    with db:
        for key, expense in keys(found):
            category = expense.category or category_of(expense.label, rules)
            added += expenses.add(db, key, replace(expense, category=category))
        imports.record(db, Path(path).name, added)
    return Result(added, len(found) - added)


def keys(found):
    """Gives each expense a key that does not change from one import to the next.

    Without a reference of the bank, two equal payments on the same day are told apart by their order.
    """
    seen = Counter()
    for expense in found:
        if expense.reference:
            yield f"{expense.bank}:{expense.reference}", expense
            continue
        same = (expense.bank, expense.day, expense.label, expense.cents)
        seen[same] += 1
        text = "|".join(map(str, (*same, seen[same])))
        yield f"{expense.bank}:{hashlib.sha256(text.encode()).hexdigest()[:16]}", expense
