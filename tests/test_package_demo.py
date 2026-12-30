"""Kiểm tra gói trong thư mục tạm, không đụng vào dist hiện hữu."""
import os
from pathlib import Path
import subprocess
import sys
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

    def test_packaged_app_starts_and_answers(self):
        """The list is kept by hand: a module or data file added to the app must reach the package too."""
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in demo.FILES:
                source = demo.ROOT / name
                if source.exists():  # the MedQuAD list lives in artifacts/, which a fresh clone lacks
                    (folder / name).parent.mkdir(parents=True, exist_ok=True)
                    (folder / name).write_bytes(source.read_bytes())
            env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
            env.update(CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", YAI_INTAKE="false", YAI_SKIP_DOTENV="1",
                       DIAGNOSIS_MODEL="disabled", YAI_STORE_PATH=str(folder / "demo.sqlite3"),
                       PYTHONIOENCODING="utf-8")
            code = ("from app import app; import danger_model; "
                    "assert danger_model.suspect('tự nhiên méo miệng, tay yếu hẳn một bên') is not None; "
                    "r = app.test_client().post('/api/chat', json={'message': 'tôi bị ho với sổ mũi'}); "
                    "assert r.status_code == 200, r.status_code; print('ok')")
            run = subprocess.run([sys.executable, "-B", "-c", code], cwd=folder, env=env, capture_output=True,
                                 text=True, encoding="utf-8", timeout=120)
            self.assertEqual("ok", run.stdout.strip()[-2:], run.stderr[-2000:])

    def test_reject_escape(self):
        for version in ("../1.0.0", "1.0.0/..", "D:/test", "1.0.0:extra"):
            with self.assertRaises(ValueError):
                demo.package(version)
        with self.assertRaises(ValueError):
            demo.safe_path(Path("../app.py"))
