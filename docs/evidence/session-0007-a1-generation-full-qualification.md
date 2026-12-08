# ARC 0007 — A1.1 full regression qualification

2026-12-08 | TESTED | TT-0 Uncertified

Founding SysOp #0 supplied terminal screenshot of isolated AWS development checkout ~/radnet-reconciliation-s005.

Tested SHA: f3b791e8898dcca3914339473d259435a3376b17
446 tests in 157.161 seconds; OK.
grep -nE 'ResourceWarning|Exception ignored' /tmp/a1-generation-full.log produced no matching lines.
git status --short produced no output.
git rev-parse HEAD matched the expected SHA exactly.

Supplied command: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -v

Prior focused 18/18, independent-process 1/1 and selected mutations 7/7 (cumulative 22/22) recorded separately. Full regression qualifies this execution and scope, not all possible security defects. Remaining gates: dependency/schema validation at authentication boundary, scaling review, restore coordination, atomic proof and bounded session registry. No production changes or remote authentication.

Runtime comparison: previous 427 tests in 150.823 seconds; +19 tests and +6.338 seconds. Atlas predicted 157 seconds and wagered under 160 seconds; actual 157.161 seconds. Two fictional Marshmellos won; Goose custody unresolved.
