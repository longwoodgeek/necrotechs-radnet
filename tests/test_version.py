"""REC-012: one software version, no journal side effects."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import radnet
from radnet.version import VERSION
from radnet.boot import render_boot
from radnet.terminal import run, station_status, SessionPolicy


class VersionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "absent.sqlite3"

    def test_package_version_matches(self):
        self.assertEqual(radnet.__version__, VERSION)

    def test_cli_version_no_journal(self):
        result = subprocess.run(
            [sys.executable, "-m", "radnet", "--db", str(self.db), "--version"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout.strip(), f"RadNet {VERSION}")
        self.assertFalse(self.db.exists())

    def test_boot_and_status_version(self):
        self.assertIn(f"v{VERSION}", render_boot(str(self.db)))
        self.assertIn(f"v{VERSION}", station_status(self.db))
        self.assertFalse(self.db.exists())

    def test_local_and_remote_terminal_version(self):
        for policy in (SessionPolicy(), SessionPolicy(remote=True, allow_posting=False, allow_export=False)):
            with self.subTest(remote=policy.remote):
                output = []
                run(self.db, input_fn=lambda prompt: "0", output_fn=output.append, policy=policy)
                self.assertIn(f"RADNET BBS v{VERSION}", "\n".join(output))
                self.assertFalse(self.db.exists())
