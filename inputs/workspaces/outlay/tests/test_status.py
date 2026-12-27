from .helpers import CASH, ProjectTest


class StatusTest(ProjectTest):
    def test_shows_each_month_and_the_last_import(self):
        self.imported(CASH + "2026-10-05,food,Tea,3.00\n2026-11-05,food,Tea,9.00\n")
        self.outlay("close", "2026-10")
        lines = self.outlay("status").splitlines()
        self.assertEqual(lines[:2], ["2026-10  1  closed", "2026-11  1    open"])
        self.assertTrue(lines[2].startswith("Last import: file.csv, on "))

    def test_an_empty_database(self):
        self.assertEqual(self.outlay("status"), "The database is empty\n")
