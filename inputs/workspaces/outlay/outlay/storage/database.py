import sqlite3

from ..errors import OutlayError
from . import migrations


def connect(path):
    """Opens the database, creates it when it is missing, and brings it up to date."""
    try:
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        migrations.apply(db)
    except sqlite3.Error as error:
        raise OutlayError(f"{path} cannot be used: {error}.") from None
    return db
