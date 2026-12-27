from outlay import config
from outlay.errors import OutlayError

from .helpers import ProjectTest


class ConfigTest(ProjectTest):
    def test_works_without_a_file(self):
        found = config.load(self.folder / "outlay.toml")
        self.assertEqual((found.database, found.vat_rate), (self.folder / "outlay.db", 20))

    def test_the_paths_start_from_the_folder_of_the_file(self):
        path = self.write("outlay.toml", '[files]\nreports = "out"\n[vat]\nrate = 10\n')
        found = config.load(path)
        self.assertEqual((found.reports, found.vat_rate), (self.folder / "out", 10))

    def test_names_the_file_that_is_wrong(self):
        with self.assertRaises(OutlayError) as caught:
            config.load(self.write("outlay.toml", "[files"))
        self.assertIn("outlay.toml", str(caught.exception))
