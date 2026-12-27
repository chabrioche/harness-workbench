import tempfile
import unittest
from pathlib import Path

import expenses


class ExpensesTest(unittest.TestCase):
    def test_adds_up_by_category(self):
        rows = [
            {"category": "food", "amount": "12.50"},
            {"category": "travel", "amount": "30"},
            {"category": "food", "amount": "7.50"},
        ]
        self.assertEqual(expenses.total_by_category(rows), {"food": 20.0, "travel": 30.0})

    def test_writes_the_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "in.csv")
            source.write_text("date,category,amount\n2026-01-03,food,12.50\n")
            target = Path(folder, "out.txt")
            expenses.main([str(source), "--out", str(target)])
            self.assertEqual(target.read_text(), "food: 12.50\ntotal: 12.50\n")


if __name__ == "__main__":
    unittest.main()
