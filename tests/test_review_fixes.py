"""Regression tests for the review fixes: each one failed before its fix."""
import contextlib
import io
import json
import math
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path

from radnet.boards import Boards, BoardError
from radnet.boot import render_boot
from radnet.captains_log import CaptainsLog, LogError
from radnet.core import EventStore, JournalError, event_id, canonical
from radnet.station import StationError, initialize
from radnet.terminal import interactive_boards, message_boards, station_status

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import linkprobe  # noqa: E402


class Temp(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.db = self.dir / "j.sqlite3"

    def tearDown(self):
        self.temp.cleanup()


class BoardFixes(Temp):
    def test_sqlite_error_on_write_is_a_board_error(self):
        boards = Boards(self.db)
        board = boards.create_board("General", "op")
        holder = sqlite3.connect(self.db, timeout=0)
        holder.execute("BEGIN EXCLUSIVE")
        try:
            # busy_timeout is 5 s in EventStore; shorten the wait for the test.
            import radnet.core as core
            original = core.sqlite3.connect
            core.sqlite3.connect = lambda *a, **k: original(*a, **{**k, "timeout": 0.1})
            try:
                with self.assertRaises(BoardError) as caught:
                    boards.post(board, "op", "t", "b")
                self.assertIn("unavailable", str(caught.exception))
            finally:
                core.sqlite3.connect = original
        finally:
            holder.rollback()
            holder.close()

    def test_terminal_survives_write_failure(self):
        board = Boards(self.db).create_board("General", "op")
        out = []
        answers = iter(["1", "n", "op", "t", "b", "0", "0"])
        import radnet.boards as boards_module
        original = boards_module.EventStore

        class Broken:
            def __init__(self, *a, **k):
                raise sqlite3.OperationalError("database is locked")
        boards_module.EventStore = Broken
        try:
            interactive_boards(self.db, lambda prompt="": next(answers), out.append)
        finally:
            boards_module.EventStore = original
        self.assertIn("Board operation rejected: Journal write unavailable", "\n".join(out))
        self.assertEqual(len(Boards(self.db).messages(board)), 0)

    def test_new_post_is_visible_after_page_one(self):
        boards = Boards(self.db)
        board = boards.create_board("General", "op")
        for n in range(10):
            boards.post(board, "op", f"t{n}", "b")
        self.assertEqual(boards.pages(board), 1)
        boards.post(board, "op", "eleventh", "b")
        self.assertEqual(boards.pages(board), 2)
        self.assertEqual(boards.messages(board, boards.pages(board))[-1]["title"], "eleventh")
        out = []
        answers = iter(["1", "n", "op", "twelfth", "b", "0", "0"])
        interactive_boards(self.db, lambda prompt="": next(answers), out.append)
        self.assertIn("twelfth", "\n".join(out[out.index(next(l for l in out if l.startswith("Posted locally"))):]))

    def test_cross_board_reply_message(self):
        boards = Boards(self.db)
        a = boards.create_board("A", "op")
        b = boards.create_board("B", "op")
        post = boards.post(a, "op", "t", "b")
        with self.assertRaises(BoardError) as caught:
            boards.post(b, "op", "Re", "x", parent=post)
        self.assertEqual(str(caught.exception), "Reply target belongs to another board")

    def test_non_dict_bodies_are_skipped(self):
        boards = Boards(self.db)
        board = boards.create_board("General", "op")
        store = EventStore(self.db)
        boards.post(board, "op", "ok", "b")
        # Inject historical damage directly, bypassing normal validated writes.
        for seq, (kind, body) in enumerate([
                ("board.message", "just a string"),
                ("board.message", [1, 2]),
                ("board.create", ["no title"])], 3):
            event = {"schema": 1, "kind": kind, "author": "x",
                     "body": json.dumps(body), "parents": [], "local_seq": seq}
            store.db.execute("INSERT INTO events VALUES (?, ?, ?)",
                             (event_id(event), canonical(event), seq))
        store.db.commit()
        before = store.db.execute("SELECT * FROM events ORDER BY received_seq").fetchall()
        with self.assertRaisesRegex(BoardError, "Journal degraded"):
            boards.post(board, "op", "refused", "b")
        self.assertEqual(store.db.execute("SELECT * FROM events ORDER BY received_seq").fetchall(), before)
        self.assertEqual(len(store.verify()), 3)
        store.close()
        self.assertEqual([m["title"] for m in boards.messages(board)], ["ok"])
        self.assertEqual(len(boards.boards()), 1)
        self.assertIn("Journal degraded", station_status(self.db))

    def test_board_cap_holds_under_concurrency(self):
        import radnet.boards as boards_module
        self.addCleanup(setattr, boards_module, "BOARD_LIMIT", boards_module.BOARD_LIMIT)
        boards_module.BOARD_LIMIT = 6   # same code path as 100, fewer slow writes
        boards = Boards(self.db)
        for n in range(4):
            boards.create_board(f"b{n}", "op")
        errors, done = [], []

        def make(n):
            try:
                done.append(Boards(self.db).create_board(f"race{n}", "op"))
            except BoardError as exc:
                errors.append(str(exc))
        threads = [threading.Thread(target=make, args=(n,)) for n in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(done), 2)
        self.assertEqual(errors, ["Board limit reached"] * 2)
        creates = [e for _, e in boards.events() if e["kind"] == "board.create"]
        self.assertEqual(len(creates), 6)

    def test_bidi_and_c1_rejected(self):
        boards = Boards(self.db)
        board = boards.create_board("General", "op")
        for bad in ("evil‮txt", "csi\x9b31m"):
            with self.assertRaises(BoardError):
                boards.post(board, "op", bad, "b")
        self.assertEqual(boards.post(board, "  op  ", "  padded  ", "b") and
                         boards.messages(board)[0]["title"], "padded")

    def test_page_must_be_int(self):
        boards = Boards(self.db)
        board = boards.create_board("General", "op")
        with self.assertRaises(BoardError):
            boards.messages(board, True)

    def test_message_boards_page_strips_escapes(self):
        store = EventStore(self.db)
        store.append("message.create", "op", "\x1b]0;pwned\x07\x1b[31mred")
        store.close()
        self.assertNotIn("\x1b", message_boards(self.db))


class CoreFixes(Temp):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "radnet", "--db", str(self.db), *args],
                              cwd=ROOT, capture_output=True, text=True)

    def test_list_and_verify_never_create_or_change(self):
        for command in ("list", "verify"):
            result = self.run_cli(command)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no journal", result.stderr)
            self.assertFalse(self.db.exists())
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE x(a)")
            db.commit()
        result = self.run_cli("verify")
        self.assertIn("not a RadNet journal", result.stderr)
        with closing(sqlite3.connect(self.db)) as db:
            tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master")]
            mode = db.execute("PRAGMA journal_mode").fetchone()[0]
        self.assertEqual(tables, ["x"])
        self.assertNotEqual(mode, "wal")

    def test_verify_reports_damaged_rows(self):
        store = EventStore(self.db)
        good = store.append("message.create", "op", "fine")
        nested = store.append("message.create", "op", "x")
        broken = store.append("message.create", "op", "y")
        store.db.execute("UPDATE events SET envelope=? WHERE id=?", ("[" * 100000 + "]" * 100000, nested))
        store.db.execute("UPDATE events SET envelope=CAST(X'7B22FF' AS TEXT) WHERE id=?", (broken,))
        store.db.commit()
        damaged = store.verify()
        self.assertEqual(sorted(damaged), sorted([nested, broken]))
        self.assertNotIn(good, damaged)
        store.close()
        self.assertIn("Journal", station_status(self.db))   # no crash
        Boards(self.db).boards()                             # no crash

    def test_parents_must_be_lowercase_hex(self):
        store = EventStore(self.db)
        for bad in ("z" * 64, "A" * 64):
            with self.assertRaises(ValueError):
                store.append("message.create", "op", "b", [bad])
        store.close()

    def test_concurrent_appends_get_unique_sequences(self):
        EventStore(self.db).close()
        failures = []

        def writer():
            store = EventStore(self.db)
            try:
                for n in range(5):
                    store.append("message.create", "op", f"m{n}")
            except sqlite3.Error as exc:
                failures.append(exc)
            finally:
                store.close()
        threads = [threading.Thread(target=writer) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(failures, [])
        store = EventStore(self.db)
        self.assertEqual(store.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 20)
        store.close()

    def test_boot_flags_sqlite_file_without_events(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE x(a)")
            db.commit()
        self.assertIn("not a RadNet journal", render_boot(str(self.db)))

    def test_station_status_wording(self):
        EventStore(self.db).close()
        status = station_status(self.db)
        self.assertIn("stored event hash and structure checks passed", status)
        self.assertIn("records not listed here; authenticity not verified", status)
        self.assertNotIn("not integrity verified", status)


class LogFixes(Temp):
    def test_unassigned_and_private_use_accepted_controls_rejected(self):
        log = CaptainsLog(self.db)
        # U+E000 is private use (Co); U+10FFFD is unassigned (Cn) on every Python.
        log.create("op", "glyph  \U0010fffd", "body")
        self.assertEqual(len(log.browse()), 1)
        for bad in ("bidi ‮", "c1 \x9b", "bell \x07"):
            with self.assertRaises(LogError):
                log.create("op", bad, "body")

    def test_export_guard_ignores_case(self):
        log = CaptainsLog(self.db)
        log.create("op", "t", "b")
        for name in ("j.sqlite3-WAL", "J.SQLITE3-shm", "j.sqlite3-Journal", "J.sqlite3"):
            with self.assertRaises(LogError):
                log.export(self.dir / name)


class StationFixes(Temp):
    def test_labels_need_visible_text(self):
        for n, bad in enumerate(("   ", "a‮b", "a\x9bb")):
            with self.assertRaises(StationError):
                initialize(self.dir / f"s{n}.json", bad)


class LinkProbeFixes(Temp):
    def test_nan_rejected(self):
        for kwargs in (dict(latency_ms=math.nan), dict(timeout=math.nan), dict(loss=math.nan),
                       dict(latency_ms=math.inf)):
            with self.assertRaises(ValueError):
                linkprobe.simulate(count=2, **kwargs)

    def test_dotted_output_names_kept(self):
        rows = linkprobe.simulate(count=2)
        csv_path, json_path = linkprobe.export(rows, self.dir / "run.v1")
        self.assertEqual((csv_path.name, json_path.name), ("run.v1.csv", "run.v1.json"))
        csv2, _ = linkprobe.export(linkprobe.simulate(count=2), self.dir / "run.v2")
        self.assertEqual(csv2.name, "run.v2.csv")

    def test_simulation_reports_goodput_on_its_clock(self):
        rows = linkprobe.simulate(count=3, payload_bytes=100, loss=0, latency_ms=500)
        elapsed = linkprobe.synthetic_elapsed(rows, 15)
        self.assertAlmostEqual(elapsed, sum(float(r["rtt_ms"]) for r in rows) / 1000, places=3)
        self.assertEqual([r["elapsed_monotonic_s"] for r in rows][0], 0.0)
        self.assertGreater(rows[1]["elapsed_monotonic_s"], 0.4)
        _, json_path = linkprobe.export(rows, self.dir / "g", elapsed)
        summary = json.loads(json_path.read_text())["summary"]
        self.assertAlmostEqual(summary["paced_goodput_bps"], 8 * 300 / elapsed, places=3)

    def test_summarize_takes_elapsed(self):
        csv_path, _ = linkprobe.export(linkprobe.simulate(count=2, loss=0), self.dir / "s")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            linkprobe.main(["summarize", str(csv_path), "--elapsed-s", "2"])
        self.assertEqual(json.loads(out.getvalue())["paced_goodput_bps"], 8 * 128 / 2)


if __name__ == "__main__":
    unittest.main()
