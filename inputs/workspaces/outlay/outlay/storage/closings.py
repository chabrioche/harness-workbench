from datetime import date


def close(db, month):
    with db:
        db.execute("INSERT INTO closings (month, closed_on) VALUES (?, ?)", (month, date.today().isoformat()))


def is_closed(db, month):
    return db.execute("SELECT 1 FROM closings WHERE month = ?", (month,)).fetchone() is not None
