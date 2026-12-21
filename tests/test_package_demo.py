"""Kiểm tra gói trong thư mục tạm, không đụng vào dist hiện hữu."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import package_demo as demo


class CleanDemoTests(TestCase):
    def test_allowlist_and_integrity(self):
        with TemporaryDirectory() as tmp, patch.object(demo, "ROOT", Path(tmp).resolve()), \
                patch.object(demo, "FILES", ["app.py"]):
            (demo.ROOT / "app.py").write_text("pass")
            (demo.ROOT / "history.sqlite3").touch()
            expected = demo.package("1.0.0")
            target = demo.ROOT / demo.BASE / "1.0.0"
            self.assertFalse(target.exists())
            self.assertEqual(expected, demo.package("1.0.0", build=True))
            self.assertFalse((target / "history.sqlite3").exists())
            with self.assertRaises(FileExistsError):
                demo.package("1.0.0", build=True)
            (target / "app.py").write_text("changed")
            with self.assertRaises(ValueError):
                demo.package("1.0.0", verify=True)

    def test_reject_escape(self):
        for version in ("../1.0.0", "1.0.0/..", "D:/test", "1.0.0:extra"):
            with self.assertRaises(ValueError):
                demo.package(version)
        with self.assertRaises(ValueError):
            demo.safe_path(Path("../app.py"))
