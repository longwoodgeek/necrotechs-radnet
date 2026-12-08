# ARC Session 0006 — Remote SQLite resource protection

Date: 2026-12-07  
Operation Phoenix  
Certification: **TT-0 Uncertified**  
Scope: development integration branch only; no production deployment or main merge.

## Baseline and implementation

Integration branch: `integration/pr8-pr9`. Inspected remote head:
`8df02349855cf3bf45bd699ea30c3641ec65ec1f` (documentation only), parent software
`7db921772c3c1aca6f8211736e65f7dbafdccde2`. The previous 331/331 in 95.107s is
Gerry's operator-attested AWS checkpoint, not a measurement of this change.

Remote journal readers now use a shared, explicitly read-only connection policy:

- A monotonic two-second elapsed budget, checked by SQLite's progress handler
  every 1,000 VM instructions and again before a successful connection scope exits.
- A cumulative 2,000,000-instruction budget across statements and cursor fetching
  on that connection. This is SQLite VM work, not CPU instructions or row count.
- A 250 ms SQLite busy timeout for each lock wait, independent of the progress
  callback: SQLite does not invoke that callback while its busy handler waits.
- Connections close on success, interruption and lock errors. Existing service
  errors discard partial read results and report journal unavailability. A failed
  remote terminal board read returns to the main menu instead of automatically
  repeating a failing query without caller input.

The budgets apply per read connection, not to an entire interactive session.
They are initial development defaults, pending qualification on representative
AWS/SBC archives and storage; they are not permanent protocol requirements.
No dependencies, schema changes, persistent PRAGMAs, journal-mode changes or
write-path changes were introduced. Local callers keep the default five-second
SQLite lock timeout and no progress handler. Existing journal data and log-chain
validation remain in place; no validation was bypassed for speed.

## Reader audit

| Entry point | SQLite reader | Policy |
| --- | --- | --- |
| One-request Doorbell: recent messages | `terminal.page` → `message_boards` → `read_events` | Explicit remote-read flag |
| One-request and interactive Doorbell: status | `terminal.page` → `station_status` → `damaged_events`, including schema queries | Explicit remote-read flag; existing presentation preserved |
| Interactive Doorbell: boards/posts | `remote_boards` → `Boards._read` | Remote service flag |
| Interactive Doorbell: log browse/history | `remote_log` → `CaptainsLog._snapshot` | Remote service flag |
| Telnet: boards and paginated posts | `SessionHandler` → remote `SessionPolicy` → `interactive_boards` → `Boards._read` | Remote service flag |
| Telnet: log browse/history/search | Remote `SessionPolicy` → `interactive_log` → `CaptainsLog._snapshot` | Remote service flag |
| Telnet: station status | Remote `SessionPolicy` → `station_status` → `damaged_events` | Remote connection policy |
| Local CLI/core/boot/bridge | Existing local service and `EventStore` readers | Existing local behavior retained |
| Members and credentials | Separate member database | Not called by these unauthenticated listeners; unchanged |
| Capability evidence and station identity | JSONL/JSON files, not SQLite | Unchanged; separate resource work remains |

The helper is installed before any statement on each remote read connection,
including schema inspection and iteration. Remote write and export permissions
remain disabled by the existing session policy. No authentication is implied.

## Verification

Local environment: macOS, Python 3.14.6. The testing snapshot was retrieved through
the connected GitHub tools because direct terminal HTTPS access timed out. All
repository text files were retrieved at the inspected baseline; archived PNG
evidence was not downloaded. The remote commit is built on the original Git tree,
preserving all unchanged files and archived images. This is not an AWS execution
or physical modem qualification.

The new regression module exercises real SQLite recursive queries, cursor
fetching, multiple statements, deterministic elapsed-clock expiry, exclusive
rollback-journal locks, recovery, read-only enforcement, missing-file behavior,
unchanged journal bytes, integrity checking, local compatibility and actual
Doorbell/interactive Doorbell/Telnet handler routing. Budget failures return no
partial board/log/event results. Disabling the progress handler made both the
cursor-fetch and cumulative-statement tests fail; restoring it made them pass.

The existing Doorbell command-rejection fixture now uses a short relative
temporary path and asserts that its payload is within the protocol limit. A long
macOS temporary path previously tested oversized-input rejection accidentally.

Focused command:

```bash
python3 -m unittest discover -s tests -p 'test_remote_sqlite.py' -v
```

Full command:

```bash
python3 -m unittest discover -s tests -v
```

Final local results:

- Focused: **13/13 PASS in 3.708s**, also run with ResourceWarning treated as an error.
- Full: **344/344 PASS in 102.445s**, exit 0; no failures, errors or ResourceWarnings.
- Independent review: no outstanding findings after the test-fixture correction.
- `git diff --check`: clean.

Classification: **TESTED locally (software regression), AWS operator acceptance
pending**. Gerry should rerun both commands on the AWS checkout
`~/radnet-reconciliation-s005` at the exact delivered commit before recording a
new operator acceptance checkpoint. Runtime differences from earlier AWS runs
are not performance comparisons.

## Outstanding resource limits

These are **cooperative SQLite VM budgets**, not hard process deadlines. Neither
socket timeouts nor this handler preempt arbitrary Python computation. JSON
decoding, canonicalization, hashing, integrity/log-chain validation, projection,
sorting, sanitization, wrapping and response encoding can run between callbacks
or after the connection closes. The exit check may reject an overdue result, but
does not undo time or memory already consumed.

An individual SQLite native operation (for example, scanning a large string),
database opening, filesystem I/O, mutex waits, OS scheduling and stalled storage
can delay progress callbacks. The busy timeout bounds SQLite busy-handler waits,
not those operations; repeated lock waits are not a single 250 ms request limit.
Consequently two seconds is not a guaranteed total request completion time.

Whole-journal materialization, large stored envelopes, Python object memory,
response-generation CPU/memory, JSON/JSONL side-file size, cumulative session work,
global connection/admission/thread budgets and storage quotas remain outstanding.
Existing pagination/output truncation does not bound the work done beforehand.
Hard isolation or process-level resource enforcement would require separate work.
Physical LFD3K-SM qualification and comprehensive security acceptance also remain
outstanding. This patch does not certify hardware, transport or emergency use.
