import unittest

from outlay.services import vat


class VatTest(unittest.TestCase):
    def test_takes_the_part_that_is_included(self):
        self.assertEqual(vat.included(12000, 20), 2000)

    def test_half_a_cent_goes_up(self):
        self.assertEqual(vat.included(3, 20), 1)

    def test_the_vat_of_a_refund_is_negative(self):
        self.assertEqual(vat.included(-12000, 20), -2000)

    def test_uses_the_rate(self):
        self.assertEqual(vat.included(11000, 10), 1000)
