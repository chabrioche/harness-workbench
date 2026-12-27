from .helpers import CASH, ProjectTest


class YearTest(ProjectTest):
    def test_shows_a_column_per_month(self):
        self.imported(CASH + "2026-10-05,food,Tea,3.00\n2026-11-05,food,Tea,9.00\n2026-11-06,travel,Bus,12.00\n")
        self.assertEqual(self.outlay("year", "2026").splitlines(), [
            "        2026-10  2026-11   year",
            "food       3.00     9.00  12.00",
            "travel     0.00    12.00  12.00",
            "total      3.00    21.00  24.00",
            "",
            "VAT included: 4.00",
        ])

    def test_refuses_a_year_without_expenses(self):
        self.assertIn("There is no expense in 2025", self.outlay("year", "2025", code=1))
