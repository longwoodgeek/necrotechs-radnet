# ARC 0008 — Lifecycle mutation campaign, initial result

2026-12-11 | TESTED — gate not passed | TT-0 Uncertified

Operator screenshot IMG_1280.png shows set -o pipefail and python3 tools/lifecycle_mutation_audit.py 2>&1 | tee /tmp/a2-lifecycle-mutation.log. Audit source and post-run HEAD a695e1639a3c9c4c6d8ee7ce6dee1cdeef0e19a9; git status --short empty. M01–M09 and M11–M15 KILLED; M10 historical duplicate identity SURVIVED. 14/15 (93.33%). Runtime not shown. Screenshot not archived here.

Root cause by source review: test_historical_duplicate_grant_id sets adjacent child ID equal to root ID, while child.parent already equals root ID. This creates a self-parent record rejected by independent _valid guard even when historical duplicate-ID check is removed. Test does not isolate M10. Keep original test; add nonadjacent duplicate-ID case with otherwise valid depth, timestamps, unique principals and links, plus positive control with distinct ID. Retarget M10 to new test without changing mutation or production logic. Preserve original survivor result; rerun required. Original historical tally 63 + 14 = 77 selected case kills, plus nine prior repeat kills = 86 successful executions; one survivor. No production changes.

## M10 rematch — December 11, 2026

Founding SysOp #0 supplied two screenshots (IMG_1281.jpeg and IMG_1282.png). Focused suite reports Ran 47 tests in 0.286s; OK. grep -nE 'ResourceWarning|Exception ignored' /tmp/a2-lifecycle-requalification.log produced no matches. The focused invocation and its own HEAD are not visible. Subsequent mutation invocation python3 tools/lifecycle_mutation_audit.py 2>&1 | tee /tmp/a2-lifecycle-mutation-rerun.log is visible; audit source and post-run HEAD 3a227584fca3293beb0be63211cd969d8ea2be78, git status --short empty. All M01–M15 KILLED, including M10 historical duplicate identity; selected mutants killed 15/15. Mutation runtime and warning scan not shown. Screenshots observed in conversation, not archived here.

M10 resolution: added nonadjacent duplicate ID test with valid control and retargeted the same mutation. Original adjacent duplicate test preserved; no production implementation change in remediation. Original 14/15 survivor result remains above. Selected campaign now 15/15 at rematch revision. Historical selected case tally 78 successful cases (63 prior plus 15 lifecycle), 23 additional successful repeat executions (nine prior plus fourteen lifecycle repeats), 101 total recorded successful kills, one historical survivor occurrence, zero unresolved survivors in these selected campaigns. Counts not exhaustive or necessarily distinct defect classes.

Expected combined regression now 650 (603 previously passed together plus 47 focused lifecycle tests). Full regression at new revision pending. Synthetic lifecycle only; authoritative history, trusted time, actual administrative authority, breadth limits and incident quarantine remain open. No production activation, main merge or First Contact changes. TT-0 Uncertified.

The Network Remembers. HONK!
