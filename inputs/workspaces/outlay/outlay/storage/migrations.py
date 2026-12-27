"""The changes of the database, in order. One that was released is never edited: add another one."""

from ..errors import OutlayError

MIGRATIONS = (
    # 1: version 2.0.0
    """
    CREATE TABLE expenses (
        key TEXT PRIMARY KEY,
        day TEXT NOT NULL,
        label TEXT NOT NULL,
        category TEXT NOT NULL,
        cents INTEGER NOT NULL,
        bank TEXT NOT NULL
    );
    """,
    # 2: version 2.1.0
    """
    CREATE TABLE closings (
        month TEXT PRIMARY KEY,
        closed_on TEXT NOT NULL
    );
    """,
    # 3: version 2.2.0
    """
    CREATE INDEX expenses_by_day ON expenses (day);
    """,
    # 4: version 2.3.0
    """
    CREATE TABLE imports (
        file TEXT NOT NULL,
        imported_on TEXT NOT NULL,
        added INTEGER NOT NULL
    );
    """,
)


def version(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def apply(db):
    current = version(db)
    if current > len(MIGRATIONS):
        raise OutlayError(f"The database comes from a newer version of outlay (schema {current}).")
    for number, script in enumerate(MIGRATIONS[current:], current + 1):
        db.executescript(f"BEGIN; {script} PRAGMA user_version = {number}; COMMIT;")
