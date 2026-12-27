from .helpers import CASH, ProjectTest


class SearchTest(ProjectTest):
    def test_finds_a_part_of_the_label(self):
        self.imported(CASH + "2026-11-05,food,Coffee beans,12.50\n2026-11-06,food,Tea,3.00\n")
        self.assertEqual(self.outlay("search", "BEANS"), "2026-11-05  Coffee beans  food  12.50\n")

    def test_a_percent_sign_is_only_a_character(self):
        self.imported(CASH + "2026-11-05,food,Tea,3.00\n")
        self.assertEqual(self.outlay("search", "%"), "No expense found\n")
