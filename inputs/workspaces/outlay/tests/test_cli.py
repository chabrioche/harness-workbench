import contextlib
import io

from outlay import __version__, cli

from .helpers import CASH, ProjectTest


class CliTest(ProjectTest):
    def test_shows_the_version(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            cli.main(["--version"])
        self.assertEqual(out.getvalue(), f"outlay {__version__}\n")

    def test_another_database_can_be_used(self):
        path = self.write("one.csv", CASH + "2026-11-05,food,Tea,3.00\n")
        self.outlay("--db", str(self.folder / "other.db"), "import", path)
        self.assertEqual(self.outlay("status"), "The database is empty\n")

    def test_a_short_form_of_an_option_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["summary", "2026-11", "--ou", "x"])
