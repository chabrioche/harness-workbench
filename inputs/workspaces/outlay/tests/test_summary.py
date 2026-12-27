from .helpers import CASH, ProjectTest


class SummaryTest(ProjectTest):
    def summary(self, text, *args):
        self.imported(CASH + text)
        self.outlay("summary", "2026-11", "--out", str(self.folder / "out.txt"), *args)
        return (self.folder / "out.txt").read_text()

    def test_gives_each_category_then_the_total(self):
        self.assertEqual(self.summary("2026-11-05,travel,Train,20.00\n2026-11-06,food,Market,12.50\n"),
                         "food: 12.50\ntravel: 20.00\ntotal: 32.50\n")

    def test_leaves_the_other_months_out(self):
        self.assertEqual(self.summary("2026-11-05,food,Market,12.50\n2026-12-01,food,Market,9.00\n"),
                         "food: 12.50\ntotal: 12.50\n")

    def test_goes_to_the_folder_of_the_reports(self):
        self.imported(CASH + "2026-11-05,food,Market,12.50\n")
        self.outlay("summary", "2026-11")
        self.assertTrue((self.folder / "reports/2026-11-summary.txt").is_file())

    def test_refuses_a_month_without_expenses(self):
        self.assertIn("There is no expense in 2026-10", self.outlay("summary", "2026-10", code=1))

    def test_refuses_what_is_not_a_month(self):
        self.assertIn("is not a month", self.outlay("summary", "november", code=1))
