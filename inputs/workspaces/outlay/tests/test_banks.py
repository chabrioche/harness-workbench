import tempfile
import unittest
from pathlib import Path

from outlay import banks
from outlay.errors import OutlayError

from .helpers import CASH, CRELIA, NORBANK, POSTALIS


class BanksTest(unittest.TestCase):
    def read(self, text, encoding="utf-8"):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "export.csv"
            path.write_text(text, encoding=encoding)
            return banks.read(path)

    def assertRefused(self, message, text):
        with self.assertRaises(OutlayError) as caught:
            self.read(text)
        self.assertIn(message, str(caught.exception))


class CashTest(BanksTest):
    def test_reads_a_payment_with_its_category(self):
        found, = self.read(CASH + "2026-11-05,food,Market,12.50\n")
        self.assertEqual((found.day, found.category, found.label, found.cents, found.bank),
                         ("2026-11-05", "food", "Market", 1250, "cash"))

    def test_an_error_names_the_file_and_the_line(self):
        self.assertRefused("export.csv, line 3: 'x' is not an amount.",
                           CASH + "2026-11-05,food,Market,12.50\n2026-11-06,food,Market,x\n")


class NorbankTest(BanksTest):
    def test_a_payment_becomes_positive(self):
        found, = self.read(NORBANK + "05/11/2026;LEROY PRO;-38,20;N1\n")
        self.assertEqual((found.day, found.label, found.cents, found.reference),
                         ("2026-11-05", "LEROY PRO", 3820, "N1"))

    def test_a_refund_becomes_negative(self):
        found, = self.read(NORBANK + "05/11/2026;LEROY PRO;12,40;N2\n")
        self.assertEqual(found.cents, -1240)

    def test_the_mark_at_the_start_of_the_file_is_left_out(self):
        self.assertEqual(len(self.read(NORBANK + "05/11/2026;LEROY;-1,00;N1\n", "utf-8-sig")), 1)


class CreliaTest(BanksTest):
    def test_reads_a_payment(self):
        found, = self.read(CRELIA + "2026-11-05,TRAIN LYON,42.50,,C1\n")
        self.assertEqual((found.label, found.cents, found.reference), ("TRAIN LYON", 4250, "C1"))

    def test_a_refund_is_negative(self):
        found, = self.read(CRELIA + "2026-11-05,TRAIN LYON,,42.50,C2\n")
        self.assertEqual(found.cents, -4250)


class PostalisTest(BanksTest):
    def test_skips_the_lines_before_the_header(self):
        found, = self.read(POSTALIS + "05/11/2026;Boulangerie;8,40;\n")
        self.assertEqual((found.day, found.label, found.cents, found.reference),
                         ("2026-11-05", "Boulangerie", 840, ""))

    def test_a_refund_is_negative(self):
        found, = self.read(POSTALIS + "05/11/2026;Boulangerie;;8,40\n")
        self.assertEqual(found.cents, -840)

    def test_reads_the_encoding_of_the_bank(self):
        found, = self.read(POSTALIS + "05/11/2026;Café;8,40;\n", "cp1252")
        self.assertEqual(found.label, "Café")

    def test_an_error_counts_the_lines_before_the_header(self):
        self.assertRefused("line 5: 'x' is not an amount.", POSTALIS + "05/11/2026;Café;x;\n")


class UnknownFileTest(BanksTest):
    def test_refuses_a_file_that_no_bank_writes(self):
        self.assertRefused("no bank writes a file that starts with 'a,b'", "a,b\n1,2\n")

    def test_refuses_a_missing_file(self):
        with self.assertRaises(OutlayError):
            banks.read("missing.csv")
