# ARC 0008 — Lifecycle mutation campaign, initial result

2026-12-11 | TESTED — gate not passed | TT-0 Uncertified

Operator screenshot IMG_1280.png shows set -o pipefail and python3 tools/lifecycle_mutation_audit.py 2>&1 | tee /tmp/a2-lifecycle-mutation.log. Audit source and post-run HEAD a695e1639a3c9c4c6d8ee7ce6dee1cdeef0e19a9; git status --short empty. M01–M09 and M11–M15 KILLED; M10 historical duplicate identity SURVIVED. 14/15 (93.33%). Runtime not shown. Screenshot not archived here.

Root cause by source review: test_historical_duplicate_grant_id sets adjacent child ID equal to root ID, while child.parent already equals root ID. This creates a self-parent record rejected by independent _valid guard even when historical duplicate-ID check is removed. Test does not isolate M10. Keep original test; add nonadjacent duplicate-ID case with otherwise valid depth, timestamps, unique principals and links, plus positive control with distinct ID. Retarget M10 to new test without changing mutation or production logic. Preserve original survivor result; rerun required. Original historical tally 63 + 14 = 77 selected case kills, plus nine prior repeat kills = 86 successful executions; one survivor. No production changes.
