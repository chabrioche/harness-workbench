"""A closed month as a JSON file that is kept, with a checksum of its expenses."""

import hashlib
import json

from ..services import vat
from .files import target


def write(settings, month, expenses):
    path = target(settings, month, "archive.json")
    lines = [[expense.day, expense.category, expense.label, expense.cents, expense.bank] for expense in expenses]
    total = sum(expense.cents for expense in expenses)
    content = {
        "month": month,
        "total": total,
        "vat": vat.included(total, settings.vat_rate),
        "checksum": checksum(lines),
        "expenses": lines,
    }
    path.write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def checksum(lines):
    return hashlib.sha256(json.dumps(lines, ensure_ascii=False).encode()).hexdigest()
