import json
import tempfile
import unittest
from pathlib import Path

from radnet.boards import Boards
from radnet.bridge import BridgeError, clean, export_bundle, import_bundle, read_bundle
from radnet.station import initialize
from radnet.terminal import interactive_boards


def write_bundle(path, records, network="axis", header=None):
    head = header or {"format": "radnet-bridge", "version": 1, "network": network,
                      "station": "0123456789abcdef", "records": len(records)}
    Path(path).write_text("\n".join(json.dumps(r) for r in [head, *records]) + "\n", encoding="utf-8")


class Station:
    """A journal plus its own station identity in its own folder."""

    def __init__(self, root, name):
        self.dir = Path(root) / name
        self.dir.mkdir()
        self.db = str(self.dir / "j.sqlite3")
        self.identity = initialize(self.dir / "radnet-station.json", name)
        self.boards = Boards(self.db)

    def export(self, name="out.jsonl"):
        path = self.dir / name
        export_bundle(self.db, path)
        return path

    def import_(self, path):
        return import_bundle(self.db, path)


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.a = Station(self.root, "alpha")
        self.b = Station(self.root, "bravo")
        self.board = self.a.boards.create_board("Field reports", "Longwood")
        self.first = self.a.boards.post(self.board, "Longwood", "LP-008", "ten probes")
        self.reply = self.a.boards.post(self.board, "Rev", "Re: LP-008", "nice", parent=self.first)

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_trip_and_reply_mapping(self):
        bundle = self.a.export()
        header, body = read_bundle(bundle)
        self.assertEqual(header["station"], self.a.identity["station_id"])
        self.assertEqual(len(body), 3)
        result = self.b.import_(bundle)
        self.assertEqual((result["boards_created"], result["posts_created"], result["rejected"]), (1, 2, 0))
        [board] = self.b.boards.boards()
        self.assertEqual(board["origin"], f"radnet:{self.a.identity['station_id']}:{self.board}")
        first, reply = self.b.boards.messages(board["id"])
        self.assertEqual(reply["parent"], first["id"])
        self.assertEqual(first["origin"], f"radnet:{self.a.identity['station_id']}:{self.first}")

    def test_reimport_is_deduplicated(self):
        bundle = self.a.export()
        self.b.import_(bundle)
        again = self.b.import_(bundle)
        self.assertEqual((again["boards_created"], again["posts_created"], again["duplicates"]), (0, 0, 3))
        # Importing a station's own export back changes nothing either.
        own = self.a.import_(bundle)
        self.assertEqual((own["posts_created"], own["duplicates"]), (0, 3))

    def test_origin_survives_second_hop(self):
        self.b.import_(self.a.export())
        [board] = self.b.boards.boards()
        self.b.boards.post(board["id"], "bravo-op", "From B", "hello")
        back = self.a.import_(self.b.export())
        self.assertEqual((back["boards_created"], back["posts_created"], back["duplicates"]), (0, 1, 3))
        titles = [m["title"] for m in self.a.boards.messages(self.board)]
        self.assertEqual(titles, ["LP-008", "Re: LP-008", "From B"])

    def test_missing_parent_kept_as_note(self):
        bundle = self.root / "axis.jsonl"
        write_bundle(bundle, [
            {"type": "board", "origin": "axis:0123456789abcdef:sn_support", "title": "Sysop Support"},
            {"type": "post", "origin": "axis:0123456789abcdef:3f9a1c2b", "board": "axis:0123456789abcdef:sn_support",
             "parent": "axis:0123456789abcdef:00000001", "author": "Rev", "title": "Re: hi", "body": "reply"},
        ])
        result = self.b.import_(bundle)
        self.assertEqual((result["posts_created"], result["parents_missing"]), (1, 1))
        [board] = self.b.boards.boards()
        [post] = self.b.boards.messages(board["id"])
        self.assertIsNone(post["parent"])
        self.assertTrue(post["parent_missing"])
        out = []
        answers = iter(["1", "1", "n", "0", "0"])
        interactive_boards(self.b.db, lambda prompt="": next(answers), out.append)
        text = "\n".join(out)
        self.assertIn("[via AXIS, unverified]", text)
        self.assertIn("has not received", text)

    def test_cleaning_and_truncation(self):
        self.assertEqual(clean("\x1b[1;31mRED\x1b[0m text\x07", 100, "x"), "RED text")
        self.assertEqual(clean("   ", 100, "(empty)"), "(empty)")
        self.assertEqual(clean(None, 100, "(empty)"), "(empty)")
        long = clean("y" * 5000, 4000, "x")
        self.assertEqual(len(long), 4000)
        self.assertTrue(long.endswith("[truncated]"))
        self.assertEqual(clean("line1\nline2\tend", 100, "x"), "line1\nline2\tend")

    def test_bad_records_rejected_not_fatal(self):
        bundle = self.root / "bad.jsonl"
        write_bundle(bundle, [
            {"type": "board", "origin": "AXIS:bad origin", "title": "x"},
            {"type": "board", "origin": "axis:0123456789abcdef:ok", "title": "OK"},
            {"type": "post", "origin": "axis:0123456789abcdef:p1", "board": "axis:0123456789abcdef:nope",
             "title": "t", "body": "b"},
            {"type": "poll", "origin": "axis:0123456789abcdef:p2"},
            ["not", "an", "object"],
        ])
        with bundle.open("a", encoding="utf-8") as stream:
            stream.write("{not json\n")
        result = self.b.import_(bundle)
        self.assertEqual((result["boards_created"], result["rejected"]), (1, 5))
        self.assertTrue(all(e.startswith("line ") for e in result["errors"]))

    def test_bad_headers(self):
        bundle = self.root / "h.jsonl"
        for header in ({"format": "other", "version": 1, "network": "axis"},
                       {"format": "radnet-bridge", "version": 2, "network": "axis"},
                       {"format": "radnet-bridge", "version": 1, "network": "AXIS NET"}):
            write_bundle(bundle, [], header=header)
            with self.assertRaises(BridgeError):
                self.b.import_(bundle)
        bundle.write_text("", encoding="utf-8")
        with self.assertRaises(BridgeError):
            self.b.import_(bundle)

    def test_caps(self):
        from radnet import bridge
        bundle = self.root / "big.jsonl"
        write_bundle(bundle, [{"type": "board", "origin": "axis:a:b", "title": "x" * (bridge.MAX_LINE + 1)}])
        with self.assertRaises(BridgeError):
            self.b.import_(bundle)
        write_bundle(bundle, [{"type": "board", "origin": f"axis:a:{n}", "title": "t"}
                              for n in range(bridge.MAX_RECORDS + 1)])
        with self.assertRaises(BridgeError):
            self.b.import_(bundle)

    def test_export_never_overwrites_and_needs_identity(self):
        bundle = self.a.export()
        with self.assertRaises(FileExistsError):
            export_bundle(self.a.db, bundle)
        bare = self.root / "bare"
        bare.mkdir()
        db = str(bare / "j.sqlite3")
        Boards(db).create_board("B", "op")
        with self.assertRaises(BridgeError):
            export_bundle(db, bare / "out.jsonl")
        self.assertFalse((bare / "out.jsonl").exists())

    def test_import_without_identity_still_works(self):
        bare = self.root / "bare2"
        bare.mkdir()
        db = str(bare / "j.sqlite3")
        result = import_bundle(db, self.a.export())
        self.assertEqual(result["posts_created"], 2)


if __name__ == "__main__":
    unittest.main()
