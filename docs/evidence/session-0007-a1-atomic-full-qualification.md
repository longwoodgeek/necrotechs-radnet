# ARC 0007 — A1.2 full regression qualification

2026-12-08 | TESTED | TT-0 Uncertified

Founding SysOp #0 supplied terminal screenshot from isolated AWS development checkout ~/radnet-reconciliation-s005.

Tested SHA: 21bff4baf260bda0793656a1aa923174da5cf64c, exact match with expected and independently verified GitHub branch HEAD.
Ran 466 tests in 177.741 seconds; OK.
grep -nE 'ResourceWarning|Exception ignored' /tmp/a1-atomic-full.log produced no matching lines.
git status --short produced no output.

Supplied command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -v

A1.2 focused 14/14 (13.98s), independent-process 2/2 (6.026s), selected mutation audit 7/7. Cumulative historical selected audit cases 29/29, not necessarily distinct source mutations, not exhaustive coverage or a fresh rerun of all prior mutation campaigns.

Compared with prior 446 tests in 157.161s, +20 tests and +20.580 seconds (13.09%). Atlas predicted 179s and wagered under 180s; actual 177.741s, margin 2.259s, prediction error 1.259s. Three fictional Marshmellos won, five cumulative; Goose escrow balance unresolved.

A1.2 execution qualification complete within tested scope. A1.3 bounded session admission, expiry, ownership, concurrency, restore coordination, scaling and authorization remain open. No remote credential exposure, production deployment or main merge authorized.
