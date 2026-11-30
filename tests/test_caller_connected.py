"""A connected caller is shown as connected, and only as far as the modem reported it."""
import socket
import tempfile
import threading
import unittest
from pathlib import Path

from radnet.capability_screen import dashboard
from radnet.telnet import RadnetServer, TelnetSession, describe_caller, parse_link_report
from radnet.terminal import SessionPolicy, page

REPORT = b"v=1 modem=TEST kind=radio caller=- tier=SF10 bps=3906 snr=11.5 rssi=-37 retrains=0 lz=0"
RADIO = parse_link_report(REPORT)
WIFI = parse_link_report(b"v=1 modem=TEST kind=wifi caller=- tier=WIFI")


def policy(link):
    return SessionPolicy(remote=True, link=lambda: link)


class CallerConnected(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "missing.sqlite3"

    def row(self, screen, label):
        return next(line for line in screen.splitlines() if line.startswith(label))

    def test_wording(self):
        self.assertEqual(describe_caller(RADIO), "CONNECTED / LORA SF10 3906 BPS (MODEM-REPORTED)")
        self.assertEqual(describe_caller(WIFI), "CONNECTED / WI-FI MODEM (MODEM-REPORTED)")
        self.assertEqual(describe_caller(None), "CONNECTED / TCP")
        self.assertEqual(describe_caller({"v": "1", "kind": "radio"}), "CONNECTED / LORA (MODEM-REPORTED)")
        self.assertEqual(describe_caller({"kind": "radio", "bps": "junk"}), "CONNECTED / LORA (MODEM-REPORTED)")

    def test_radio_caller_is_not_shown_as_not_connected(self):
        screen = dashboard(self.db, 100, remote=True, link=RADIO)
        self.assertIn("CONNECTED / LORA SF10 3906 BPS", self.row(screen, "CALLER"))
        self.assertIn("CALLER CONNECTED (MODEM-REPORTED)", self.row(screen, "LORA TRANSPORT"))
        self.assertNotIn("NOT CONNECTED", screen)
        self.assertIn("LIVE VERIFICATION: NONE", screen)
        self.assertIn("NO LIVE HARDWARE PROBES", screen)

    def test_wifi_and_plain_callers_do_not_claim_lora(self):
        for link in (WIFI, None):
            screen = dashboard(self.db, 100, remote=True, link=link)
            self.assertIn("CONNECTED / ", self.row(screen, "CALLER"))
            self.assertIn("NOT CONNECTED", self.row(screen, "LORA TRANSPORT"))

    def test_local_console_unchanged(self):
        screen = page("7", self.db)
        self.assertNotIn("CALLER", screen)
        self.assertIn("NOT CONNECTED", screen)
        self.assertNotIn("Caller", page("2", self.db))
        # A link alone, without a remote session, changes nothing.
        self.assertEqual(dashboard(self.db, 80, link=RADIO), dashboard(self.db, 80))

    def test_pages_follow_the_session_policy(self):
        self.assertIn("CALLER", page("7", self.db, policy(RADIO)))
        self.assertIn("Caller: CONNECTED / LORA SF10 3906 BPS (MODEM-REPORTED)", page("2", self.db, policy(RADIO)))
        self.assertIn("Caller: CONNECTED / TCP", page("2", self.db, policy(None)))
        self.assertFalse(self.db.exists())

    def test_narrow_screens_still_fit(self):
        for width in (24, 36, 80):
            for line in dashboard(self.db, width, remote=True, link=RADIO).splitlines():
                self.assertLessEqual(len(line), width)

    def test_first_report_is_announced_once_and_later_reports_still_count(self):
        seen = []
        session = TelnetSession(None, on_link=seen.append)
        sub = bytes([255, 250, 90])
        end = bytes([255, 240])
        session._feed(sub + b"garbage" + end)
        self.assertEqual(seen, [])
        session._feed(sub + REPORT + end)
        session._feed(sub + REPORT.replace(b"SF10 bps=3906", b"SF9 bps=7031") + end)
        self.assertEqual(len(seen), 1)
        self.assertEqual(session.link["tier"], "SF9")

    def test_caller_sees_it_over_the_socket_and_operator_log_shows_it(self):
        log = []
        server = RadnetServer(("127.0.0.1", 0), self.db, log=log.append, settle=0.3, idle_timeout=5)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with socket.create_connection(server.server_address, timeout=5) as conn:
            conn.sendall(bytes([255, 251, 90, 255, 250, 90]) + REPORT + bytes([255, 240]) + b"7\r\n0\r\n0\r\n")
            data = b""
            while b"Disconnecting" not in data:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
        self.assertIn(b"CALLER CONNECTED", data.replace(b"\r\n", b" "))
        callers = [line for line in log if " caller " in line]
        self.assertEqual(len(callers), 1, log)
        self.assertIn("CONNECTED / LORA SF10 3906 BPS", callers[0])


if __name__ == "__main__":
    unittest.main()
