# ARC Session 0006 — Journal materialization acceptance

Date: 2026-12-07. Operation Phoenix. TESTED (regression checkpoint); TT-0 Uncertified.

Operator Gerry reports 387 tests in 98.531 seconds, OK, on AWS checkout ~/radnet-reconciliation-s005, branch integration/pr8-pr9. Operator subsequently confirmed SHA 8317455c651044d599d2b554a8a31d17a4bb4a11 in chat; raw git output not supplied. GitHub HEAD matched before this evidence commit. Previous baseline 379; eight additional tests. Session 0005 baseline 313; cumulative increase 74.

Remote SQLite connections enforce 256 KiB native length/row limit, 8 MiB cumulative returned data and 4096 returned rows, alongside existing cooperative execution and lock budgets. Local behavior retained. Regression coverage includes exact boundaries, cumulative accounting, Unicode, oversized values, cleanup, service rejection and archive preservation.

These limits do not guarantee total process memory or hard execution deadlines. Large archives may become unavailable remotely until indexed projections are implemented. Python 3.11+ required for sqlite3.Connection.setlimit. Sustained-load and physical modem qualification remain outstanding. No production deployment or main merge authorized. Next: final adversarial review and ARC closure.
