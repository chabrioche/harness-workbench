import unittest

from outlay.models import Expense
from outlay.services import totals


def expense(category, cents, day="2026-11-05"):
    return Expense(day, "x", cents, "cash", category=category)


class TotalsTest(unittest.TestCase):
    def test_adds_up_each_category(self):
        found = totals.by_category([expense("food", 1250), expense("food", 50), expense("travel", 200)])
        self.assertEqual(found, {"food": 1300, "travel": 200})

    def test_a_refund_is_subtracted(self):
        self.assertEqual(totals.by_category([expense("food", 1250), expense("food", -250)]), {"food": 1000})

    def test_no_expense_gives_no_category(self):
        self.assertEqual(totals.by_category([]), {})

    def test_separates_the_months(self):
        found = totals.by_category_and_month([expense("food", 100), expense("food", 200, "2026-12-01")])
        self.assertEqual(found, {"food": {"2026-11": 100, "2026-12": 200}})
