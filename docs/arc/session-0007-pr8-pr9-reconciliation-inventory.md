# ARC 0007 — PR #8/#9 reconciliation inventory (initial review)

2026-12-08 | Operation Phoenix | TT-0 Uncertified | review in progress

Both original PRs are open and unmerged. #8 source feature/lfd3k-listener-axis-bridge at 25f6156121f0438a50ef446ab44eae5ee9440f5a targets feature/founding-users-v0.8; #9 source fix/review-findings at b36f682ab5b3013d67dfdcbd6430c23f310c744c targets main. Earlier direct source-branch comparisons returned 404. Original PR patch inventories retrieved successfully. Current integration source and named regression tests inspected for principal requirements. This is a requirement-level preliminary inventory, not a complete line-by-line patch equivalence review.

## PR #8
- RETAINED (source/test evidence): offline AXIS bridge export/import, origin deduplication, reply mapping, missing parent handling, sanitization, no overwrite, remote origin labels; tests/test_bridge.py and tests/test_remote_origin.py.
- RETAINED (test inventory): Telnet negotiation, bounded line handling, modem reports, caller status, slow link policy and local console behavior; tests/test_telnet_listener.py and tests/test_caller_connected.py.
- SUPERSEDED: unauthenticated remote posting option intentionally prohibited; concurrent local posting and transaction ownership retained. tests/test_remote_posting_cli.py, tests/test_transaction_ownership.py and test_telnet_listener.py.
- RETAINED / further qualification OPEN: historical modem and AXIS validation evidence is listed in PR patch and integration comparison; physical retest on current code, binary evidence equivalence and live connector qualification outstanding. Earlier hardware evidence not current hardware acceptance.

## PR #9
- RETAINED (all 22 original named regression methods found in current tests/test_review_fixes.py): board write errors, non-object bodies, damaged journal verification, read-only CLI opening, post navigation, cross-board reply, atomic board cap, Unicode compatibility, boot schema checks, parent ID validation, concurrent append sequencing, terminal controls, case-insensitive export guard, selective board reads, LinkProbe finite parameters/dotted paths/synthetic time and measured elapsed duration. Source inspected for transaction, journal, board read and LinkProbe mechanisms; full patch-by-patch equivalence remains OPEN.
- DEFERRED / OPEN: Captain's Log whole-journal verification performance (preserve fail-closed policy), WAL/SHM reader sidecars, Python 3.10 timestamp compatibility (current remote SQLite length API requires 3.11+). No claim these were fixed by original PR.

## Gate
Current accepted combined regression 427/427 with operator-reported clean warning audit. Do not equate test names or pass count with complete source equivalence. Complete file-level and behavior review, record unresolved changes, preserve contributor attribution and historical evidence, review CI and proposed consolidated PR before requesting explicit SysOp merge authorization. No PR state changes, main merge or production deployment authorized.
