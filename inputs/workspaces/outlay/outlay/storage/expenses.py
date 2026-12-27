from ..models import Expense


def add(db, key, expense):
    """Adds an expense, and returns whether it is new."""
    done = db.execute(
        "INSERT OR IGNORE INTO expenses (key, day, label, category, cents, bank) VALUES (?, ?, ?, ?, ?, ?)",
        (key, expense.day, expense.label, expense.category, expense.cents, expense.bank))
    return done.rowcount == 1


def of_period(db, period):
    """The expenses of a month, such as 2026-11, or of a year, such as 2026."""
    return _read(db, "WHERE day LIKE ? || '-%'", (period,))


def containing(db, text):
    """The expenses whose label contains this text."""
    return _read(db, "WHERE instr(lower(label), lower(?))", (text,))


def without_rule(db):
    """The labels that no rule knows, the most frequent first."""
    return [(row["label"], row["count"]) for row in db.execute(
        "SELECT label, count(*) AS count FROM expenses WHERE category = 'other' AND bank != 'cash'"
        " GROUP BY label ORDER BY count DESC, label")]


def months(db):
    """The months that have expenses, with their number."""
    return [(row["month"], row["count"]) for row in db.execute(
        "SELECT substr(day, 1, 7) AS month, count(*) AS count FROM expenses GROUP BY month ORDER BY month")]


def _read(db, where, values):
    found = db.execute(f"SELECT * FROM expenses {where} ORDER BY day, key", values)
    return [Expense(row["day"], row["label"], row["cents"], row["bank"], category=row["category"]) for row in found]
