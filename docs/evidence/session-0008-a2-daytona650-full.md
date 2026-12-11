# ARC 0008 — Daytona 650 full regression observed result

2026-12-11 | TESTED (aggregate result observed; T4 completion pending) | TT-0 Uncertified

Founding SysOp #0 supplied AWS terminal screenshot IMG_1283.png from ~/radnet-reconciliation-s005 showing Ran 650 tests in 294.862s; OK. Expected revision 3a227584fca3293beb0be63211cd969d8ea2be78 was verified during preceding lifecycle mutation rematch, not shown in this regression screenshot. Prescribed invocation: python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -v with pipefail and tee /tmp/a2-daytona650-full.log. Invocation, warning scan, current SHA and cleanliness not visible; T4 completion awaits confirmation. Screenshot observed in conversation, not archived here.

Previous full regression 603 in 295.606s; increase 47 tests (7.79%), observed runtime decrease 0.744s. Not a controlled performance benchmark. Lifecycle focused 47/47 and selected mutation rematch 15/15 previously recorded; 101 recorded successful mutant executions including 23 repeats, one historical survivor resolved. No fresh mutation results claimed here.

Wager VI: Gerry accepted fictional five-Marshmello wager and predicted 296s; Atlas predicted 297s and proposed closest absolute error scoring with 296.500s tie because both predictions were below original 300s threshold. Revised scoring not separately explicitly confirmed. Actual 294.862s, absolute errors Gerry 1.138s and Atlas 2.138s. Gerry wins under proposed closest-prediction rule. Test integrity supersedes wager.

Synthetic authority lifecycle only. Authoritative historical event storage, trusted time, role mapping, actual grant administration, independent review and physical crash durability remain open. No production activation or main merge.

## Post-run evidence supplement — December 11, 2026

Founding SysOp #0 supplied screenshot IMG_1284.png from ~/radnet-reconciliation-s005. grep -nE 'ResourceWarning|Exception ignored' /tmp/a2-daytona650-full.log returned no matches. git rev-parse HEAD returned 3a227584fca3293beb0be63211cd969d8ea2be78, matching the expected regression and preceding mutation rematch revision. git status --short returned no output. Together with the earlier 650/650 in 294.862s screenshot, this confirms the observed regression result and post-run checks. Original instrumentation invocation remains not independently visible; strict T4 invocation confirmation outstanding. No production qualification implied. Screenshot observed in conversation, not archived here.
