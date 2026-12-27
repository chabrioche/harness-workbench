from datetime import date


def record(db, file, added):
    db.execute("INSERT INTO imports (file, imported_on, added) VALUES (?, ?, ?)",
               (file, date.today().isoformat(), added))


def last(db):
    """The last import, or None."""
    return db.execute("SELECT * FROM imports ORDER BY rowid DESC LIMIT 1").fetchone()
