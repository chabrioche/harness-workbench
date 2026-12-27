import sqlite3
import unittest

from outlay.storage import migrations


class MigrationsTest(unittest.TestCase):
    def test_each_released_schema_can_be_brought_up_to_date(self):
        for released in range(1, len(migrations.MIGRATIONS)):
            with self.subTest(released):
                db = sqlite3.connect(":memory:")
                self.addCleanup(db.close)
                for script in migrations.MIGRATIONS[:released]:
                    db.executescript(script)
                db.execute(f"PRAGMA user_version = {released}")
                db.execute("INSERT INTO expenses VALUES ('k', '2026-11-05', 'Coffee', 'food', 200, 'cash')")
                migrations.apply(db)
                self.assertEqual(migrations.version(db), len(migrations.MIGRATIONS))
                self.assertEqual(db.execute("SELECT count(*) FROM expenses").fetchone()[0], 1)
