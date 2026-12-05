# S005 — Combined regression evidence

Date: 2026-12-05. Operator-executed AWS isolated checkout, Linux x86_64, Python 3.13.5. Evidence source: user-supplied terminal screenshots in S005 conversation. Raw logs remain on operator host; not independently retrieved or archived here. No production changes.

## Initial integration candidate

Commit 69896c6d9958e8a2f2b37635b06ca8ce9aab1712. Initial checkout HEAD and clean status shown.

- python3 -m unittest discover -s tests -p 'test_transaction_ownership.py' -v: 7/7, 0.014s.
- python3 -m unittest discover -s tests -p 'test_journal_protection.py' -v: 4/4, 0.010s.
- python3 -m unittest discover -s tests -v: 284 run, one failure, 95.168s. Failure: test_review_fixes.CoreFixes.test_station_status_wording, expected previous wording "most recent events checked (not listed here)". Actual wording stated recent envelopes decoded, not integrity verified. Preserve initial negative evidence in ~/radnet-S005-regression-69896c6.txt (operator was instructed to capture this log; file contents not fetched).

## Corrected candidate

Commit 01e6b9b77626782a9c7ba788102fbede37770a20: corrected status to report stored event hash and structure checks, records not listed and authenticity not verified. Removed redundant recent read; updated wording assertions without dropping purpose.

Operator screenshot reports full suite: Ran 284 tests in 95.911s, OK. No failures or skips reported. This is a successful operator-reported combined regression at intended corrected candidate; screenshot does not itself show final HEAD, working tree status, exact invocation or exit code. Confirm those before attaching exact-commit certification. Expected log ~/radnet-S005-regression-01e6b9b.txt, not retrieved. Focused review suite separately not evidenced. Integration remote HEAD confirmed at corrected commit when recording this note.

Previous historical v0.8C3A baseline: 203 tests in 85.230s. Difference 81 tests (+39.90%), 10.681s (+12.53%). Different test mixes; not operational latency or controlled performance comparison.

LinkProbe output in screenshot explicitly simulation: two acknowledged of two, median RTT approximately 445.4165 ms, max 473.74 ms, paced goodput null. Not real RF evidence.

## Acceptance boundary

Regression milestone passed per operator screenshot. Not full Operation Reconciliation acceptance. Remaining ratified safeguards, journal performance and recovery, independent interoperability, and authorization gates remain pending. No production deployment or PR closure authorized. Next: confirm final checkout and log provenance, then continue REC-014 and remaining safeguards with targeted regression coverage. Preserve full logs without overwriting prior failure evidence.

Evidence before assertion. Preserve and Persevere. Polish before new.
