"""REC-019 CLI rejects legacy unauthenticated posting before binding."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class RemotePostingCLITests(unittest.TestCase):
    def test_cli_rejects_unauthenticated_posting(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "absent.sqlite3"
            result = subprocess.run(
                [sys.executable, "-m", "radnet", "--db", str(db),
                 "serve", "--allow-posting"], capture_output=True, text=True,
                timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("requires authentication", result.stderr)
            self.assertFalse(db.exists())
