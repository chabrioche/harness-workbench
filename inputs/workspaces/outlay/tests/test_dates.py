import unittest

from outlay import dates
from outlay.errors import OutlayError


class DatesTest(unittest.TestCase):
    def test_reads_the_format_of_a_bank(self):
        self.assertEqual(dates.day("05/11/2026", "%d/%m/%Y"), "2026-11-05")

    def test_refuses_a_day_that_does_not_exist(self):
        with self.assertRaises(OutlayError):
            dates.day("2026-02-30")

    def test_accepts_a_month(self):
        self.assertEqual(dates.month("2026-11"), "2026-11")

    def test_refuses_what_is_not_a_month(self):
        for text in ("2026", "2026-13", "11-2026", "november"):
            with self.subTest(text), self.assertRaises(OutlayError):
                dates.month(text)

    def test_refuses_what_is_not_a_year(self):
        for text in ("26", "2026-11"):
            with self.subTest(text), self.assertRaises(OutlayError):
                dates.year(text)

    def test_gives_the_month_of_a_day(self):
        self.assertEqual(dates.month_of("2026-11-05"), "2026-11")
