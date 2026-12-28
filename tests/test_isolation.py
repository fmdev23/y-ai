"""The default test run never reads the machine's .env and never writes the real conversation store."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import environment
from app import app


class IsolationTest(unittest.TestCase):
    def test_the_local_env_file_is_not_read(self):
        with patch.object(Path, "read_text", side_effect=AssertionError("read .env")):
            environment.load_environment()

    def test_cloud_understanding_starts_switched_off(self):
        self.assertEqual(os.environ.get("YAI_SKIP_DOTENV"), "1")
        self.assertNotIn(str(Path(app.root_path) / ".runtime"), app.config["STORE_PATH"])


if __name__ == "__main__":
    unittest.main()
