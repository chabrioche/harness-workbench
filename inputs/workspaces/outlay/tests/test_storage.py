import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from outlay.errors import OutlayError
from outlay.models import Expense
from outlay.storage import database, expenses, migrations


class StorageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "outlay.db"

    def open(self):
        db = database.connect(self.path)
        self.addCleanup(db.close)
        return db

    def test_a_new_database_is_up_to_date(self):
        self.assertEqual(migrations.version(self.open()), len(migrations.MIGRATIONS))

    def test_opening_it_again_changes_nothing(self):
        with closing(database.connect(self.path)) as db, db:
            expenses.add(db, "k", Expense("2026-11-05", "Coffee", 200, "cash", category="food"))
        self.assertEqual(len(expenses.of_period(self.open(), "2026-11")), 1)

    def test_refuses_a_database_from_a_newer_version(self):
        with closing(database.connect(self.path)) as db:
            db.execute("PRAGMA user_version = 99")
        with self.assertRaises(OutlayError):
            database.connect(self.path)

    def test_refuses_a_file_that_is_not_a_database(self):
        self.path.write_text("not a database, but long enough to be read as one" * 20)
        with self.assertRaises(OutlayError):
            database.connect(self.path)

    def test_a_key_is_only_added_once(self):
        db, coffee = self.open(), Expense("2026-11-05", "Coffee", 200, "cash", category="food")
        self.assertTrue(expenses.add(db, "k", coffee))
        self.assertFalse(expenses.add(db, "k", coffee))

    def test_the_expenses_come_in_the_order_of_the_days(self):
        db = self.open()
        for key, day in (("a", "2026-11-09"), ("b", "2026-11-02")):
            expenses.add(db, key, Expense(day, "Coffee", 200, "cash", category="food"))
        self.assertEqual([item.day for item in expenses.of_period(db, "2026")], ["2026-11-02", "2026-11-09"])
