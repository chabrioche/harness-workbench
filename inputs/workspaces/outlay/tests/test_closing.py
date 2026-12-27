from .helpers import CASH, ProjectTest

COFFEE = CASH + "2026-11-05,food,Coffee,2.00\n"


class ClosingTest(ProjectTest):
    def test_a_closed_month_refuses_new_expenses(self):
        self.imported(COFFEE)
        self.assertEqual(self.outlay("close", "2026-11"), "2026-11 is closed\n")
        path = self.write("late.csv", CASH + "2026-11-30,food,Tea,3.00\n")
        self.assertIn("2026-11 is closed", self.outlay("import", path, code=1))

    def test_the_other_months_stay_open(self):
        self.imported(COFFEE)
        self.outlay("close", "2026-11")
        self.assertIn("1 added", self.imported(CASH + "2026-12-01,food,Tea,3.00\n"))

    def test_a_month_is_closed_once(self):
        self.imported(COFFEE)
        self.outlay("close", "2026-11")
        self.assertIn("already closed", self.outlay("close", "2026-11", code=1))

    def test_an_empty_month_cannot_be_closed(self):
        self.assertIn("nothing to close", self.outlay("close", "2026-11", code=1))
