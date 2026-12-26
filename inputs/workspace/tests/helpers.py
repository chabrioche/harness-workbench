"""What the tests share: a project of their own, in a temporary folder."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from outlay import cli

RULES = "text,category\nleroy,materials\ntrain,travel\nbakery,food\n"
NORBANK = "Date;Libellé;Montant;Référence\n"
CRELIA = "date,merchant,debit,credit,operation\n"
CASH = "date,category,label,amount\n"
POSTALIS = "Compte Postalis 0042;;;\nTitulaire : Atelier Brume;;;\n;;;\nDate;Libellé;Débit;Crédit\n"


class ProjectTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "data").mkdir()
        self.write("data/rules.csv", RULES)

    def write(self, name, text, encoding="utf-8"):
        path = self.folder / name
        path.write_text(text, encoding=encoding)
        return str(path)

    def outlay(self, *args, code=0):
        """Runs a command, checks its exit code, and returns what it prints."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            found = cli.main(["--config", str(self.folder / "outlay.toml"), *args])
        self.assertEqual(found, code, out.getvalue() + err.getvalue())
        return err.getvalue() if code else out.getvalue()

    def imported(self, text, name="data/file.csv"):
        return self.outlay("import", self.write(name, text))
