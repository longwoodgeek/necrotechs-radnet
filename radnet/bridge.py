"""Offline board bridge bundle (radnet-bridge v1): export and import boards and posts.

A bundle is JSON Lines: one header line, then board and post records in receipt
order. Every record carries a portable origin reference,
``<network>:<station>:<native id>``, because RadNet event IDs include the local
receipt sequence and differ on every node. Import deduplicates on origin and
maps replies by origin.

This is the RadNet half of an AXIS BBS connector: an AXIS board (or any other
system) can write and read the same bundle. Nothing here is signed or
authenticated. Imported authors and origins are claims, shown as unverified.
The journal stays append-only, so a deletion or moderation decision made on the
other system does not propagate here.
"""
import json
import os
import re
from pathlib import Path

from .boards import Boards, BoardError

FORMAT = "radnet-bridge"
VERSION = 1
MAX_BYTES = 8 * 1024 * 1024
MAX_LINE = 16 * 1024
MAX_RECORDS = 5000   # each append rescans the journal; keep imports bounded

ORIGIN = re.compile(r"[a-z0-9-]{1,16}:[A-Za-z0-9._-]{1,64}:[A-Za-z0-9._-]{1,128}")
NETWORK = re.compile(r"[a-z0-9-]{1,16}")
ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|[@-Z\\-_])")
TRUNCATED = " [truncated]"


class BridgeError(ValueError):
    pass


def local_origin(station_id, event_id):
    return f"radnet:{station_id}:{event_id}"


def clean(value, limit, fallback):
    """Make untrusted text fit the board limits: no ANSI, no control characters."""
    text = ANSI.sub("", value if isinstance(value, str) else "")
    text = "".join(ch if ch in "\n\t" or (ord(ch) >= 32 and ord(ch) != 127) else " " for ch in text)
    text = text.strip()
    if not text:
        return fallback
    if len(text) > limit:
        text = text[:limit - len(TRUNCATED)].rstrip() + TRUNCATED
    return text


def _origin(value, field):
    if not isinstance(value, str) or not ORIGIN.fullmatch(value):
        raise BridgeError(f"{field}: invalid origin reference")
    return value


def _station_id(station_path):
    from .station import load, StationError
    try:
        identity = load(station_path)
    except StationError as exc:
        raise BridgeError(f"station identity unreadable: {exc}") from exc
    return identity["station_id"] if identity else None


def _state(service, station_id):
    """Map origin -> local id for boards and posts already in the journal."""
    boards, posts, post_board = {}, {}, {}
    for board in service.boards():
        boards[board["origin"] or (station_id and local_origin(station_id, board["id"]))] = board["id"]
    known = set(boards.values())
    for eid, event in service.events():
        if event.get("kind") != "board.message":
            continue
        try:
            data = json.loads(event["body"])
            board_id = data["board_id"]
        except (ValueError, KeyError, TypeError):
            continue
        if board_id not in known:
            continue
        origin = data.get("origin") if isinstance(data.get("origin"), str) else None
        posts[origin or (station_id and local_origin(station_id, eid))] = eid
        post_board[eid] = board_id
    boards.pop(None, None)
    posts.pop(None, None)
    return boards, posts, post_board


def export_bundle(db_path, out_path, station_path=None):
    """Write every board and post to a new file. Never overwrites."""
    station_path = Path(station_path) if station_path else Path(db_path).parent / "radnet-station.json"
    station_id = _station_id(station_path)
    if station_id is None:
        raise BridgeError("export needs a station identity (see docs/station-v0.5.md); "
                          "origins must be unique to this station")
    service = Boards(db_path)
    records = []
    origins = {}
    raw = {eid: event for eid, event in service.events()}
    for board in service.boards():
        board_origin = board["origin"] or local_origin(station_id, board["id"])
        origins[board["id"]] = board_origin
        records.append({"type": "board", "origin": board_origin, "title": board["title"],
                        "author": raw[board["id"]].get("author", "unknown")})
    for eid, event in raw.items():
        if event.get("kind") != "board.message":
            continue
        try:
            data = json.loads(event["body"])
        except (ValueError, KeyError, TypeError):
            continue
        if not isinstance(data, dict) or data.get("board_id") not in origins:
            continue
        origin = data.get("origin") if isinstance(data.get("origin"), str) else local_origin(station_id, eid)
        origins[eid] = origin
        parent = data.get("parent")
        parent_origin = origins.get(parent) if parent else data.get("parent_origin")
        records.append({"type": "post", "origin": origin, "board": origins[data["board_id"]],
                        "parent": parent_origin if isinstance(parent_origin, str) else None,
                        "author": event.get("author", "unknown"), "title": data.get("title", ""),
                        "body": data.get("body", "")})
    header = {"format": FORMAT, "version": VERSION, "network": "radnet",
              "station": station_id, "records": len(records)}
    lines = [json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
             for r in [header, *records]]
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    # Preserve exclusive creation on removable media without hard links.
    created = None
    try:
        with os.fdopen(fd, "wb") as stream:
            created = os.fstat(stream.fileno())
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        # Clean up only our failed export in the operator-owned directory.
        try:
            if created is not None and os.path.samestat(created, os.lstat(out_path)):
                os.unlink(out_path)
        except OSError:
            pass
        raise
    return {"boards": sum(r["type"] == "board" for r in records),
            "posts": sum(r["type"] == "post" for r in records)}


def read_bundle(in_path):
    path = Path(in_path)
    if path.stat().st_size > MAX_BYTES:
        raise BridgeError("bundle too large")
    with path.open("r", encoding="utf-8") as stream:
        lines = stream.read().splitlines()
    if not lines:
        raise BridgeError("empty bundle")
    if any(len(line) > MAX_LINE for line in lines):
        raise BridgeError("bundle line too long")
    try:
        header = json.loads(lines[0])
    except ValueError as exc:
        raise BridgeError("header is not JSON") from exc
    if not isinstance(header, dict) or header.get("format") != FORMAT or header.get("version") != VERSION:
        raise BridgeError("not a radnet-bridge v1 bundle")
    if not isinstance(header.get("network"), str) or not NETWORK.fullmatch(header["network"]):
        raise BridgeError("header: invalid network name")
    body = [line for line in lines[1:] if line.strip()]
    if len(body) > MAX_RECORDS:
        raise BridgeError("too many records")
    return header, body


def import_bundle(db_path, in_path, station_path=None, importer="bridge"):
    """Append boards and posts not already present. Returns a summary dict."""
    station_path = Path(station_path) if station_path else Path(db_path).parent / "radnet-station.json"
    station_id = _station_id(station_path)
    header, body = read_bundle(in_path)
    service = Boards(db_path)
    boards, posts, post_board = _state(service, station_id)
    summary = {"network": header["network"], "boards_created": 0, "posts_created": 0,
               "duplicates": 0, "parents_missing": 0, "rejected": 0, "errors": []}

    def reject(number, reason):
        summary["rejected"] += 1
        if len(summary["errors"]) < 20:
            summary["errors"].append(f"line {number}: {reason}")

    for number, line in enumerate(body, 2):
        try:
            record = json.loads(line)
            if not isinstance(record, dict):
                raise BridgeError("record is not an object")
            kind = record.get("type")
            origin = _origin(record.get("origin"), "origin")
            if kind == "board":
                if origin in boards:
                    summary["duplicates"] += 1
                    continue
                boards[origin] = service.create_board(
                    clean(record.get("title"), 100, "(untitled board)"),
                    clean(record.get("author"), 32, importer), origin=origin)
                summary["boards_created"] += 1
            elif kind == "post":
                if origin in posts:
                    summary["duplicates"] += 1
                    continue
                board_id = boards.get(_origin(record.get("board"), "board"))
                if board_id is None:
                    raise BridgeError("board not present in this journal or bundle")
                parent_ref = record.get("parent")
                parent = parent_origin = None
                if parent_ref is not None:
                    parent_ref = _origin(parent_ref, "parent")
                    parent = posts.get(parent_ref)
                    if parent is None or post_board.get(parent) != board_id:
                        parent, parent_origin = None, parent_ref
                        summary["parents_missing"] += 1
                eid = service.post(board_id, clean(record.get("author"), 32, "unknown"),
                                   clean(record.get("title"), 100, "(no subject)"),
                                   clean(record.get("body"), 4000, "(empty)"),
                                   parent=parent, origin=origin, parent_origin=parent_origin)
                posts[origin] = eid
                post_board[eid] = board_id
                summary["posts_created"] += 1
            else:
                raise BridgeError("unknown record type")
        except (BridgeError, BoardError, ValueError) as exc:
            reject(number, str(exc))
    return summary
