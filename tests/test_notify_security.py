"""Credential file handling must not expose values or inherit permissive modes."""
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import notify


class NotifySecurityTests(unittest.TestCase):
    def test_save_token_uses_private_directory_and_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "private" / "config.json"
            with patch.object(notify, "CONFIG", config):
                saved = notify.save_token("not-a-real-token")
            self.assertEqual(saved, config)
            self.assertEqual(stat.S_IMODE(config.parent.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o600)

    def test_empty_token_is_rejected(self):
        with self.assertRaises(ValueError):
            notify.save_token("   ")


if __name__ == "__main__":
    unittest.main()
