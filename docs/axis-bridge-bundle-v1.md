# Board bridge bundle (radnet-bridge v1)

Status: **experimental.** Proposed in issue #7 as the RadNet half of the AXIS connector (roadmap item 6). Validation status is at the end of this page.

The bundle moves boards and posts between a RadNet journal and another system, such as an [AXIS BBS](https://github.com/revjmoney/axis-bbs) board, as a plain file. It is offline: no socket, no live link, no federation. Carry the file however you like (USB stick, rncp, email).

```
python -m radnet --db radnet-dev.sqlite3 bridge export out.jsonl
python -m radnet --db radnet-dev.sqlite3 bridge import in.jsonl
```

Export needs a station identity (`radnet-station.json` beside the journal, or `--station <file>`; see [station v0.5](station-v0.5.md)), because origins must be unique to the station. Export never overwrites a file. Import prints a summary: boards and posts created, duplicates skipped, replies whose parent is missing, and rejected records with their line numbers.

## Why origins

A RadNet event ID hashes the whole envelope, including `local_seq`, the local receipt order. The same post stored on two stations therefore has two different event IDs. The bundle gives every board and post a portable **origin reference** instead:

```
<network>:<station>:<native id>
network    [a-z0-9-]{1,16}         e.g. radnet, axis
station    [A-Za-z0-9._-]{1,64}    RadNet station UUID, AXIS board id, ...
native id  [A-Za-z0-9._-]{1,128}   RadNet event ID, AXIS post id, ...
```

An imported board or post keeps its origin in the event body (`"origin"`), and a later export writes that same origin again rather than wrapping it in a new one. That way a post that travels A to B to C to A is recognised and skipped. Posts created on this station get `radnet:<station_id>:<event id>`.

## Format

UTF-8 JSON Lines. Line 1 is the header; every other line is one record. Records appear in the exporting station's receipt order, so a parent comes before its replies.

```json
{"format":"radnet-bridge","version":1,"network":"radnet","station":"<uuid>","records":3}
{"type":"board","origin":"radnet:<uuid>:<event id>","title":"Field reports","author":"Longwood"}
{"type":"post","origin":"radnet:<uuid>:<event id>","board":"radnet:<uuid>:<board event id>","parent":null,"author":"Longwood","title":"LP-008","body":"..."}
{"type":"post","origin":"axis:<board id>:<post id>","board":"radnet:<uuid>:<board event id>","parent":"radnet:<uuid>:<event id>","author":"Rev","title":"Re: LP-008","body":"..."}
```

| Field | Records | Notes |
|---|---|---|
| `type` | all | `board` or `post`. Anything else is rejected. |
| `origin` | all | Required, see above. Duplicates are skipped. |
| `title` | all | Board titles up to 100 characters, post titles up to 100. |
| `author` | all | Up to 32 characters. A claim, shown as unverified. |
| `board` | post | Origin of the board. The board must already be in the journal or earlier in the bundle. |
| `parent` | post | Origin of the post being answered, or `null`. |
| `body` | post | Up to 4000 characters. |

Limits on import: 8 MB per file, 16 KB per line, 5000 records, and RadNet's existing 100-board cap. Text is cleaned before it is stored: ANSI escape sequences are removed, other control characters (except newline and tab) become spaces, empty fields get a placeholder such as `(no subject)`, and text over a limit is cut and marked `[truncated]`.

A reply whose parent is not in this journal, or whose parent is on a different board, is stored as a top-level post with `parent_origin` kept, and the reader shows it as a reply to a message this station has not received.

## What it does not do

- **Nothing is signed or verified.** A bundle can claim any author and any origin. Imported items are labelled `[via AXIS, unverified]` (the network name from the origin) in the board console.
- **No deletions or moderation travel.** The RadNet journal is append-only, so a post removed, hidden or killed on the other system stays here once imported.
- **No live sync.** Run import and export by hand, or from a scheduled job you control.
- Captain's Log entries, `message.create` events and station identity are not exported.

## The AXIS side

AXIS boards exchange posts with each other over their own signed protocol (Ed25519 board keys). RadNet does not speak it, which keeps RadNet free of a crypto dependency. The AXIS half of this connector, writing Sysop Net or local message areas out as this bundle and reading it back in, belongs in the AXIS repository (GPL-3.0). It is not part of this change and nothing from AXIS is copied here; this file and `radnet/bridge.py` are original MIT-licensed work.

## Validation status

- Unit tests: export/import round trip between two journals, dedupe on re-import, origin preserved across a second hop, reply mapping, missing parents, text cleaning and truncation, malformed headers and records, file and record caps, export refusing to overwrite or to run without a station identity.
- Not yet run: a bundle produced by a real AXIS board. Any later result will be recorded separately.
