# ARC 0008 — A2 full regression observed result

2026-12-10 | TESTED (result observed; T4 evidence completion pending) | TT-0 Uncertified

Founding SysOp #0 supplied a terminal screenshot labeled RadNet AWS showing the unittest summary: Ran 528 tests in 249.039s; OK. The operator reported rerunning the suite after leaving his phone in his mother's car. Screenshot shows successful suite completion, no reported failures or errors; it does not show the invocation, current SHA, warning grep or working tree status. Expected checkout SHA is 73aaffa8f94b8f9b7f5e61f0c9fab1b4b4e3c7df, previously verified during the selected mutation run, but not independently established for this rerun. Do not promote to completed T4 qualification until command/instrumentation, exact revision, warning check and clean tree are confirmed. Screenshot observed in conversation, not attached to repository.

Prior qualified A1 baseline: 500 tests in 247.586s. Observed increase: 28 tests (5.6%), 1.453s (~0.59%); not a controlled benchmark. Selected A2 mutation audit separately recorded 15/15.

Marshmello Wager IV (fictional): Atlas predicted 249s and under 250s; Gerry predicted 256s and over 250s. Actual 249.039s, absolute errors 0.039s and 6.961s respectively. Gerry acknowledged Atlas won five fictional Marshmellos; cumulative Atlas winnings 15. Test integrity supersedes wager.

No production deployment or integration authorization. Synthetic evaluator remains non-authoritative. The Network Remembers. HONK!

## Post-run evidence supplement — 2026-12-10

Founding SysOp #0 supplied a second screenshot from RadNet AWS, checkout ~/radnet-reconciliation-s005. The command grep -nE 'ResourceWarning|Exception ignored' /tmp/a2-policy-full.log produced no output. git rev-parse HEAD returned 73aaffa8f94b8f9b7f5e61f0c9fab1b4b4e3c7df, matching the expected test revision and earlier mutation audit. git status --short produced no output. This resolves the outstanding post-run revision, warning-pattern and tracked/untracked worktree checks. Together with the earlier 528/528 in 249.039s screenshot, the regression result and post-run checks are accepted as operator-supplied evidence. The actual rerun invocation is not visible in either screenshot: the prescribed command used -X tracemalloc=10 -W always::ResourceWarning, unittest discover -s tests -v and tee; instrumentation is not independently verified. Strict T4 instrumentation confirmation remains outstanding; no need to rerun solely for the post-run checks. No production or authoritative authorization certification implied.
