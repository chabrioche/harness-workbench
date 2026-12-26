from outlay.errors import OutlayError
from outlay.services.budgets import read_budgets

from .helpers import ProjectTest


class BudgetsTest(ProjectTest):
    def test_reads_the_budgets_in_cents(self):
        path = self.write("budgets.csv", "category,amount\nfood,120.00\ntravel,80\n")
        self.assertEqual(read_budgets(path), {"food": 12000, "travel": 8000})

    def test_says_when_the_file_is_missing(self):
        with self.assertRaises(OutlayError):
            read_budgets(self.folder / "missing.csv")
