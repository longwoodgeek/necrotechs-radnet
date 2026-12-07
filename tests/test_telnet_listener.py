import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock
from radnet.session_guard import SessionGuard
from pathlib import Path

from radnet.boards import Boards
from radnet.telnet import (DO, DONT, IAC, OPT_ECHO, OPT_LINK, OPT_SGA, SB, SE, WILL, WONT,
                           Disconnected, RadnetServer, TelnetSession, describe_link,
                           link_is_slow, parse_link_report)
from radnet.terminal import SessionPolicy, run

REPORT = b"v=1 modem=AXISMODEM-0000 kind=radio caller=- tier=SF7 bps=21875 snr=6.5 rssi=-81 retrains=0 lz=1.8"


class FakeSocket:
    """Feeds scripted chunks to a TelnetSession and records what it sends."""

    def __init__(self, chunks=()):
        self.chunks = list(chunks)
        self.sent = bytearray()

    def settimeout(self, value):
        pass

    def recv(self, size):
        if not self.chunks:
            return b""
        item = self.chunks.pop(0)
        if item is socket.timeout:
            raise socket.timeout()
        return item

    def sendall(self, data):
        self.sent.extend(data)


class LinkReportTests(unittest.TestCase):
    def test_valid_report(self):
        link = parse_link_report(REPORT)
        self.assertEqual(link["tier"], "SF7")
        self.assertEqual(link["bps"], "21875")
        self.assertIn("modem-reported, unverified", describe_link(link))
        self.assertFalse(link_is_slow(link))

    def test_wifi_report_has_few_fields(self):
        link = parse_link_report(b"v=1 modem=AXISMODEM-0000 kind=wifi caller=- tier=WIFI")
        self.assertEqual(link["kind"], "wifi")
        self.assertFalse(link_is_slow(link))

    def test_rejects_bad_reports(self):
        self.assertIsNone(parse_link_report(b"v=2 kind=radio"))
        self.assertIsNone(parse_link_report(b"v=1 kind=laser"))
        self.assertIsNone(parse_link_report(b"v=1 kind=radio " + b"x" * 160))
        self.assertIsNone(parse_link_report(b"v=1 kind=radio tier=\x1b[31m"))
        self.assertIsNone(parse_link_report(b""))
        self.assertIsNone(parse_link_report("v=1 kind=radio"))

    def test_unknown_keys_and_bad_values_ignored(self):
        link = parse_link_report(b"v=1 kind=radio evil=1 modem=<script> tier=SF12 bps=1172")
        self.assertNotIn("evil", link)
        self.assertNotIn("modem", link)
        self.assertTrue(link_is_slow(link))

    def test_slow_needs_numeric_bps(self):
        self.assertFalse(link_is_slow(parse_link_report(b"v=1 kind=radio bps=fast")))
        self.assertFalse(link_is_slow(None))
        self.assertIn("no modem report", describe_link(None))


class SessionTests(unittest.TestCase):
    def test_open_offers_echo_and_sga(self):
        sock = FakeSocket([socket.timeout])
        TelnetSession(sock).open(settle=0.05)
        self.assertEqual(bytes(sock.sent[:6]), bytes([IAC, WILL, OPT_ECHO, IAC, WILL, OPT_SGA]))

    def test_accepts_modem_link_and_stores_report(self):
        offer = bytes([IAC, WILL, OPT_LINK])
        report = bytes([IAC, SB, OPT_LINK]) + REPORT + bytes([IAC, SE])
        sock = FakeSocket([offer, report, b"2\r\n"])
        session = TelnetSession(sock)
        self.assertEqual(session.readline(), "2")
        self.assertIn(bytes([IAC, DO, OPT_LINK]), bytes(sock.sent))
        self.assertEqual(session.link["tier"], "SF7")

    def test_modem_link_can_be_refused(self):
        offer = bytes([IAC, WILL, OPT_LINK])
        report = bytes([IAC, SB, OPT_LINK]) + REPORT + bytes([IAC, SE])
        sock = FakeSocket([offer + report + b"x\r"])
        session = TelnetSession(sock, modem_link=False)
        self.assertEqual(session.readline(), "x")
        self.assertIn(bytes([IAC, DONT, OPT_LINK]), bytes(sock.sent))
        self.assertIsNone(session.link)

    def test_oversized_subnegotiation_dropped(self):
        report = bytes([IAC, SB, OPT_LINK]) + b"v=1 kind=radio " + b"a" * 400 + bytes([IAC, SE])
        session = TelnetSession(FakeSocket([report + b"ok\n"]))
        self.assertEqual(session.readline(), "ok")
        self.assertIsNone(session.link)

    def test_refuses_unknown_options_once(self):
        sock = FakeSocket([bytes([IAC, DO, 24, IAC, DO, 24, IAC, WILL, 31]) + b"a\r\n"])
        session = TelnetSession(sock)
        self.assertEqual(session.readline(), "a")
        sent = bytes(sock.sent)
        self.assertEqual(sent.count(bytes([IAC, WONT, 24])), 1)
        self.assertIn(bytes([IAC, DONT, 31]), sent)

    def test_line_endings_and_backspace(self):
        sock = FakeSocket([b"ab\x08c\r\x00", b"next\r", b"\nlast\n"])
        session = TelnetSession(sock)
        self.assertEqual(session.readline(), "ac")
        self.assertEqual(session.readline(), "next")
        self.assertEqual(session.readline(), "last")
        self.assertIn(b"\b \b", bytes(sock.sent))

    def test_doubled_iac_is_data_and_escaped_on_output(self):
        sock = FakeSocket([b"\xff\xff\r\n"])
        session = TelnetSession(sock, encoding="cp437")
        self.assertEqual(session.readline(), b"\xff".decode("cp437"))
        sock.sent.clear()
        session.write(" ")   # cp437 0xFF
        self.assertEqual(bytes(sock.sent), b"\xff\xff")

    def test_line_cap(self):
        sock = FakeSocket([b"x" * 50 + b"\r\n"])
        session = TelnetSession(sock, max_line=10)
        with self.assertRaises(Disconnected):
            session.readline()
        self.assertIn(b"Input too long", bytes(sock.sent))

    def test_oversized_valid_prefix_never_executes(self):
        session = TelnetSession(FakeSocket([b"2x\n"]), max_line=1)
        with self.assertRaises(Disconnected):
            session.readline()

    def test_strict_encoding(self):
        for encoding, payload in (("utf-8", b"\xc3\n"), ("ascii", b"\x80\n")):
            with self.subTest(encoding=encoding):
                session = TelnetSession(FakeSocket([payload]), encoding=encoding)
                with self.assertRaises(Disconnected):
                    session.readline()
        self.assertEqual(TelnetSession(FakeSocket(["é\n".encode()])).readline(), "é")

    def test_pending_input_limit(self):
        session = TelnetSession(FakeSocket())
        for _ in range(8):
            session._queue(b"x" * 1024)
        with self.assertRaises(Disconnected):
            session._queue(b"x")
        self.assertEqual(len(session._pending), 8192)

    def test_deadline_applies_even_to_buffered_input(self):
        now = [0.0]
        session = TelnetSession(FakeSocket())
        session.guard = SessionGuard(15, 30, clock=lambda: now[0])
        session._queue(b"2\n")
        now[0] = 30
        with self.assertRaises(Disconnected):
            session.readline()

    def test_send_after_deadline_rejected(self):
        now = [0.0]
        sock = FakeSocket()
        session = TelnetSession(sock)
        session.guard = SessionGuard(15, 30, clock=lambda: now[0])
        now[0] = 30
        with self.assertRaises(Disconnected):
            session.send_raw(b"x")
        self.assertEqual(sock.sent, b"")

    def test_invalid_server_limits_rejected_before_bind(self):
        for options in ({"lifetime": 0}, {"idle_timeout": float("nan")},
                        {"max_sessions": 0}, {"max_line": 0}, {"settle": float("inf")}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                RadnetServer(("127.0.0.1", 0), "unused", **options)

    def test_newlines_become_crlf(self):
        sock = FakeSocket()
        TelnetSession(sock).writeline("a\nb")
        self.assertEqual(bytes(sock.sent), b"a\r\nb\r\n")

    def test_idle_timeout_and_hangup(self):
        sock = FakeSocket([socket.timeout])
        with self.assertRaises(Disconnected):
            TelnetSession(sock, idle_timeout=1).readline()
        self.assertIn(b"Idle timeout", bytes(sock.sent))
        with self.assertRaises(Disconnected):
            TelnetSession(FakeSocket([])).readline()

    def test_dont_echo_stops_echo(self):
        sock = FakeSocket([bytes([IAC, DONT, OPT_ECHO]) + b"hi\r\n"])
        session = TelnetSession(sock)
        self.assertEqual(session.readline(), "hi")
        self.assertNotIn(b"hi", bytes(sock.sent))


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "j.sqlite3")
        board = Boards(self.db).create_board("General", "op")
        Boards(self.db).post(board, "op", "Hello", "first")

    def tearDown(self):
        self.tmp.cleanup()

    def drive(self, answers, policy):
        answers = iter(answers)
        out = []
        run(self.db, input_fn=lambda prompt="": next(answers), output_fn=out.append, policy=policy)
        return "\n".join(out)

    def test_read_only_session_refuses_posting(self):
        policy = SessionPolicy(remote=True, allow_posting=False, allow_export=False)
        text = self.drive(["1", "n", "1", "n", "1", "0", "0", "0"], policy)
        self.assertIn("READ-ONLY", text)
        self.assertEqual(text.count("Posting is disabled"), 2)
        self.assertNotIn("Reply?", text)
        self.assertEqual(len(Boards(self.db).boards()), 1)

    def test_remote_log_blocks_export_and_writes(self):
        policy = SessionPolicy(remote=True, allow_posting=False, allow_export=False)
        text = self.drive(["3", "5", "2", "6", "0", "0"], policy)
        self.assertIn("Export is disabled on remote connections.", text)
        self.assertEqual(text.count("Posting is disabled"), 2)
        self.assertTrue(all(p.name.startswith("j.sqlite3") for p in Path(self.tmp.name).iterdir()))
        kinds = [event.get("kind") for _, event in Boards(self.db).events()]
        self.assertNotIn("log.create", kinds)

    def test_remote_station_status_is_truthful(self):
        link = parse_link_report(REPORT)
        policy = SessionPolicy(remote=True, allow_posting=True, link=lambda: link)
        text = self.drive(["2", "0"], policy)
        self.assertIn("Transport: TCP/TELNET SESSION", text)
        self.assertIn("Caller link (modem-reported, unverified): kind=radio", text)
        self.assertIn("READ-ONLY", text)
        self.assertNotIn("POSTING ENABLED", text)
        self.assertNotIn("Transport: NOT CONNECTED", text)

    def test_remote_policy_cannot_grant_writes_or_export(self):
        before = Boards(self.db).events()
        policy = SessionPolicy(remote=True, allow_posting=True, allow_export=True)
        text = self.drive(["1", "n", "1", "n", "1", "0", "0",
                           "3", "5", "2", "6", "0", "0"], policy)
        self.assertEqual(text.count("Posting is disabled"), 4)
        self.assertNotIn("Reply?", text)
        self.assertIn("Export is disabled", text)
        self.assertEqual(Boards(self.db).events(), before)

    def test_local_console_unchanged(self):
        text = self.drive(["2", "0"], SessionPolicy())
        self.assertIn("Transport: NOT CONNECTED", text)
        self.assertIn("LOCAL POSTING ENABLED", text)


class LoopbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "j.sqlite3")
        self.logs = []
        self.server = None

    def tearDown(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        self.tmp.cleanup()

    def start(self, **options):
        options.setdefault("log", self.logs.append)
        options.setdefault("settle", 0.05)
        self.server = RadnetServer(("127.0.0.1", 0), self.db, **options)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self.server.server_address

    @staticmethod
    def read_until(sock, marker, timeout=5.0):
        data = bytearray()
        deadline = time.monotonic() + timeout
        while marker not in data and time.monotonic() < deadline:
            sock.settimeout(max(0.05, deadline - time.monotonic()))
            try:
                chunk = sock.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            data.extend(chunk)
        return bytes(data)

    def test_modem_style_call(self):
        address = self.start(ansi=True, settle=0.6)
        with socket.create_connection(address, timeout=5) as sock:
            opening = self.read_until(sock, bytes([IAC, WILL, OPT_SGA]))
            self.assertIn(bytes([IAC, WILL, OPT_ECHO]), opening)
            # The modem offers option 90 only after the server's opening negotiation.
            sock.sendall(bytes([IAC, WILL, OPT_LINK]))
            self.assertIn(bytes([IAC, DO, OPT_LINK]), self.read_until(sock, bytes([IAC, DO, OPT_LINK])))
            slow = REPORT.replace(b"tier=SF7 bps=21875", b"tier=SF10 bps=3906")
            sock.sendall(bytes([IAC, SB, OPT_LINK]) + slow + bytes([IAC, SE]))
            menu = self.read_until(sock, b"SELECT > ")
            self.assertIn(b"READ-ONLY", menu)
            sock.sendall(b"2\r\n")
            status = self.read_until(sock, b"SELECT > ")
            self.assertIn(b"tier=SF10 bps=3906", status)
            self.assertNotIn(b"\x1b[", status)   # slow radio caller gets plain text
            sock.sendall(b"0\r\n")
            self.assertIn(b"Disconnecting", self.read_until(sock, b"REMEMBERS."))
        self.assertTrue(any("session opened" in line for line in self.logs))

    def test_plain_telnet_gets_color_and_no_link(self):
        address = self.start(ansi=True)
        with socket.create_connection(address, timeout=5) as sock:
            menu = self.read_until(sock, b"SELECT > ")
            self.assertIn(b"\x1b[32m", menu)
            sock.sendall(b"2\r\n")
            self.assertIn(b"no modem report", self.read_until(sock, b"SELECT > "))

    def test_busy_when_all_lines_used(self):
        address = self.start(max_sessions=1)
        with socket.create_connection(address, timeout=5) as first:
            self.read_until(first, b"SELECT > ")
            with socket.create_connection(address, timeout=5) as second:
                self.assertIn(b"all lines busy", self.read_until(second, b"later."))

    def test_idle_session_closed(self):
        address = self.start(idle_timeout=0.3)
        with socket.create_connection(address, timeout=5) as sock:
            self.assertIn(b"Idle timeout", self.read_until(sock, b"Idle timeout", timeout=5))

    def test_read_only_listener_does_not_create_journal(self):
        address = self.start()
        with socket.create_connection(address, timeout=5) as sock:
            self.read_until(sock, b"SELECT > ")
            sock.sendall(b"1\r\nn\r\n")
            self.assertIn(b"Posting is disabled", self.read_until(sock, b"Posting is disabled"))
        self.assertFalse(Path(self.db).exists())

    @staticmethod
    def keys(*lines):
        return "".join(line + "\r\n" for line in lines).encode("ascii")

    def test_log_reads_do_not_write(self):
        address = self.start()
        with socket.create_connection(address, timeout=5) as sock:
            self.read_until(sock, b"SELECT > ")
            sock.sendall(self.keys("3", "1", "0", "4", "radio", "0", "2"))
            self.assertIn(b"Posting is disabled", self.read_until(sock, b"Posting is disabled"))
        self.assertFalse(Path(self.db).exists())
        Boards(self.db).create_board("General", "op")
        before = len(Boards(self.db).events())
        with socket.create_connection(address, timeout=5) as sock:
            self.read_until(sock, b"SELECT > ")
            sock.sendall(self.keys("3", "1", "0", "4", "radio", "0", "0", "1", "1", "0", "0", "0"))
            self.assertIn(b"REMEMBERS.", self.read_until(sock, b"REMEMBERS."))
        self.assertEqual(len(Boards(self.db).events()), before)

    def test_concurrent_local_posting_sessions(self):
        Boards(self.db).create_board("General", "op")
        done = []
        errors = []

        def poster(name):
            try:
                posts = [line for i in range(5) for line in ("n", name, f"t{i}", "body")]
                answers = iter(["1", "1", *posts, "0", "0", "0"])
                out = []
                run(self.db, input_fn=lambda prompt="": next(answers),
                    output_fn=out.append, policy=SessionPolicy())
                done.append(any("REMEMBERS." in line for line in out))
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=poster, args=(n,)) for n in ("a", "b", "c")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(done, [True, True, True])
        kinds = [event["kind"] for _, event in Boards(self.db).events()]
        self.assertEqual(kinds.count("board.message"), 15)

    def test_server_rejects_legacy_posting_flag(self):
        with self.assertRaisesRegex(ValueError, "requires authentication"):
            RadnetServer(("127.0.0.1", 0), self.db, allow_posting=True)
        self.assertFalse(Path(self.db).exists())


if __name__ == "__main__":
    unittest.main()
