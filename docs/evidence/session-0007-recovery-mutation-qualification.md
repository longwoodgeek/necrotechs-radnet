# ARC 0007 — Recovery mutation qualification

2026-12-08 | Operation X-G00S3 II | TESTED (operator-attested selected scope) | TT-0 Uncertified

AWS development checkout ~/radnet-reconciliation-s005, integration/pr8-pr9.
Expected source SHA f8a70796b344c6ca31df2a308b239308ebb662c9 independently matched GitHub HEAD before evidence commit. Founding SysOp reports all mutants down following execution instructions. Raw audit output, local SHA and post-run clean-tree confirmation not supplied for this run.

Selected recovery mutation result: 8/8 reported killed. Cases: issuance password, account binding, security lock eligibility, combined recovery transaction recheck, stale code recheck, reissue invalidation, recovery audit atomicity, digest representation. Existing isolated archive runner requires a passing baseline and an assertion failure for a kill. No application code changes in audit commit.

Cumulative selected mutation campaigns: 15/15 reported killed (7 prior transport/resource, 8 recovery). Not exhaustive; redundant credential-deletion defenses remain independently unqualified. Prospective combined regression 427; full regression and resource audit pending. No remote authentication, production deployment or main merge authorized.
