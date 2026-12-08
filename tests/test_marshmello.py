"""Regression tests for the read-only MARSHMELLO command."""
import socket
import tempfile
import threading
import unittest
from pathlib import Path

from radnet.easter_eggs import goose_message, is_marshmello
from radnet.interactive_doorbell import HOST, serve
from radnet.terminal import run


class GooseTests(unittest.TestCase):
    def test_command_is_case_insensitive_and_exact(self):
        for value in ("marshmello", "MARSHMELLO", "  MaRsHmElLo  "):
            self.assertTrue(is_marshmello(value))
        for value in ("marshmallow", "marshmello; reboot", "0", ""):
            self.assertFalse(is_marshmello(value))

    def test_message_is_printable_and_narrow(self):
        message = goose_message()
        self.assertIn("HONK!", message)
        self.assertIn("THE NETWORK REMEMBERS.", message)
        self.assertTrue(all(len(line) <= 36 for line in message.splitlines()))
        self.assertTrue(all(ch == "\n" or 32 <= ord(ch) <= 126 for ch in message))

    def test_local_terminal_returns_to_main_without_database(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "must-not-exist.sqlite3"
            inputs = iter(("MaRsHmElLo", "0"))
            output = []
            run(str(db), input_fn=lambda _: next(inputs), output_fn=output.append)
            transcript = "\n".join(output)
            self.assertIn("HONK!", transcript)
            self.assertIn("Disconnecting.", transcript)
            self.assertFalse(db.exists())

    def test_remote_goose_then_normal_disconnect_without_database(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "must-not-exist.sqlite3"
            stop = threading.Event()
            ready = threading.Event()
            port = []
            def announce(value):
                port.append(value)
                ready.set()
            worker = threading.Thread(target=serve, args=(str(db),),
                                      kwargs={"ready": announce, "stop": stop}, daemon=True)
            worker.start()
            try:
                self.assertTrue(ready.wait(3))
                with socket.create_connection((HOST, port[0]), timeout=3) as sock:
                    sock.settimeout(3)
                    sock.sendall(b"MARSHMELLO\n0\n")
                    sock.shutdown(socket.SHUT_WR)
                    chunks = []
                    while True:
                        chunk = sock.recv(4096)
                        if not chunk:
                            break
                        chunks.append(chunk)
                transcript = b"".join(chunks).decode()
                self.assertIn("HONK!", transcript)
                self.assertNotIn("Unknown selection.", transcript)
                self.assertNotIn("No commands executed.", transcript)
                self.assertIn("Disconnected.", transcript)
                self.assertEqual(transcript.count("[0] DISCONNECT"), 1)
                self.assertFalse(db.exists())
            finally:
                stop.set()
                worker.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
