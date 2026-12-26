import json

from .helpers import CASH, ProjectTest

NOVEMBER = CASH + "2026-11-05,food,Café,1202.50\n2026-11-06,travel,Train,-20.00\n"


class ExportTest(ProjectTest):
    def test_the_spreadsheet_has_semicolons_and_decimal_commas(self):
        self.imported(NOVEMBER)
        self.outlay("export", "spreadsheet", "2026-11")
        path, = self.folder.rglob("2026-11-spreadsheet.csv")
        self.assertEqual(path.read_text(encoding="utf-8-sig"),
                         "date;category;label;amount\n2026-11-05;food;Café;1202,50\n2026-11-06;travel;Train;-20,00\n")

    def test_the_archive_holds_the_total_and_the_vat(self):
        self.imported(NOVEMBER)
        self.outlay("close", "2026-11")
        self.outlay("export", "archive", "2026-11")
        content = json.loads((self.folder / "data/2026-11-archive.json").read_text(encoding="utf-8"))
        self.assertEqual((content["total"], content["vat"], len(content["expenses"])), (118250, 19708, 2))

    def test_the_checksum_changes_with_an_expense(self):
        from outlay.exports.archive import checksum
        self.assertNotEqual(checksum([["2026-11-05", 1]]), checksum([["2026-11-05", 2]]))

    def test_an_open_month_has_no_archive(self):
        self.imported(NOVEMBER)
        self.assertIn("not closed", self.outlay("export", "archive", "2026-11", code=1))

    def test_refuses_a_month_without_expenses(self):
        self.assertIn("There is no expense", self.outlay("export", "spreadsheet", "2026-11", code=1))
