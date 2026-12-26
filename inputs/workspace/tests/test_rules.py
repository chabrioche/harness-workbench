import unittest

from outlay.errors import OutlayError
from outlay.models import Rule
from outlay.services.rules import category_of, read_rules

from .helpers import NORBANK, ProjectTest

RULES = [Rule("leroy bistro", "food"), Rule("leroy", "materials")]


class CategoryTest(unittest.TestCase):
    def test_capitals_do_not_matter(self):
        self.assertEqual(category_of("CB LEROY PRO 1204", RULES), "materials")

    def test_the_first_rule_wins(self):
        self.assertEqual(category_of("Leroy Bistro", RULES), "food")

    def test_a_label_without_a_rule_is_other(self):
        self.assertEqual(category_of("Unknown", RULES), "other")


class RulesFileTest(ProjectTest):
    def test_keeps_the_order_of_the_file(self):
        path = self.write("rules.csv", "text,category\nb,food\na,travel\n")
        self.assertEqual(read_rules(path), [Rule("b", "food"), Rule("a", "travel")])

    def test_says_when_the_file_is_missing(self):
        with self.assertRaises(OutlayError):
            read_rules(self.folder / "missing.csv")


class RulesCommandTest(ProjectTest):
    def test_shows_the_labels_without_a_rule(self):
        self.imported(NORBANK + "05/11/2026;ZED;-1,00;N1\n06/11/2026;ZED;-1,00;N2\n07/11/2026;LEROY;-1,00;N3\n")
        self.assertEqual(self.outlay("rules"), "ZED  2\n")

    def test_says_when_nothing_is_missing(self):
        self.imported(NORBANK + "07/11/2026;LEROY;-1,00;N3\n")
        self.assertEqual(self.outlay("rules"), "Every label has a rule\n")
