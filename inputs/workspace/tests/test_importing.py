from .helpers import CASH, NORBANK, ProjectTest


class ImportTest(ProjectTest):
    def test_the_rules_give_the_category(self):
        self.imported(NORBANK + "05/11/2026;LEROY PRO;-38,20;N1\n")
        self.assertIn("materials", self.outlay("search", "leroy"))

    def test_the_category_of_the_file_comes_first(self):
        self.imported(CASH + "2026-11-05,food,Train station,4.00\n")
        self.assertIn("food", self.outlay("search", "station"))

    def test_the_same_file_can_be_imported_twice(self):
        text = NORBANK + "05/11/2026;LEROY PRO;-38,20;N1\n"
        self.assertIn("1 added, 0 already known", self.imported(text))
        self.assertIn("0 added, 1 already known", self.imported(text))

    def test_a_longer_export_only_adds_what_is_new(self):
        text = NORBANK + "05/11/2026;LEROY PRO;-38,20;N1\n"
        self.imported(text)
        self.assertIn("1 added, 1 already known", self.imported(text + "06/11/2026;LEROY PRO;-5,00;N2\n"))

    def test_two_equal_payments_on_the_same_day_both_count(self):
        text = CASH + "2026-11-05,food,Coffee,2.00\n2026-11-05,food,Coffee,2.00\n"
        self.assertIn("2 added, 0 already known", self.imported(text))
        self.assertIn("0 added, 2 already known", self.imported(text))

    def test_an_error_adds_nothing(self):
        self.outlay("import", self.write("bad.csv", CASH + "2026-11-05,food,Coffee,2.00\n2026-11-06,food,Tea,x\n"),
                    code=1)
        self.assertEqual(self.outlay("status"), "The database is empty\n")

    def test_several_files_in_one_command(self):
        first = self.write("one.csv", CASH + "2026-11-05,food,Coffee,2.00\n")
        second = self.write("two.csv", NORBANK + "05/11/2026;LEROY PRO;-38,20;N1\n")
        self.assertEqual(self.outlay("import", first, second).count("1 added"), 2)

    def test_the_rules_are_needed(self):
        (self.folder / "data/rules.csv").unlink()
        path = self.write("one.csv", CASH + "2026-11-05,food,Coffee,2.00\n")
        self.assertIn("rules.csv is missing", self.outlay("import", path, code=1))
