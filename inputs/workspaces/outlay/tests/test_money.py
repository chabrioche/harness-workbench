import unittest

from outlay import money
from outlay.errors import OutlayError


class ParseTest(unittest.TestCase):
    def test_reads_a_dot_or_a_comma(self):
        self.assertEqual(money.parse("38.20"), 3820)
        self.assertEqual(money.parse("38,20"), 3820)

    def test_reads_a_negative_amount(self):
        self.assertEqual(money.parse("-12.40"), -1240)

    def test_reads_an_amount_without_cents(self):
        self.assertEqual(money.parse("12"), 1200)

    def test_one_decimal_is_ten_cents(self):
        self.assertEqual(money.parse("12.5"), 1250)

    def test_reads_the_separators_of_thousands(self):
        for text in ("1 234,56", "1\u00a0234,56", "1\u202f234,56", "1.234,56"):
            with self.subTest(text):
                self.assertEqual(money.parse(text), 123456)

    def test_refuses_what_is_not_an_amount(self):
        for text in ("", "twelve", "12.345", "1-2", "12,5O"):
            with self.subTest(text), self.assertRaises(OutlayError):
                money.parse(text)


class ShowTest(unittest.TestCase):
    def test_always_shows_two_decimals(self):
        self.assertEqual(money.show(1200), "12.00")
        self.assertEqual(money.show(5), "0.05")

    def test_shows_the_sign_of_a_refund(self):
        self.assertEqual(money.show(-1240), "-12.40")
        self.assertEqual(money.show(-5), "-0.05")
