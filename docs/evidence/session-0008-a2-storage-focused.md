# ARC 0008 — A2.13.1 persistent policy storage focused evidence

2026-12-10 | TESTED (focused result observed; final cleanliness check pending) | TT-0 Uncertified

Founding SysOp #0 supplied AWS Lightsail Debian screenshot from ~/radnet-reconciliation-s005. Explicit branch fetch and detached checkout show 8bd1fd42a0de6f393bfc19a4fe1edcc7691c041f before and after testing. Observed set -o pipefail and python3 -X tracemalloc=10 -W always::ResourceWarning -m unittest discover -s tests -p test_authorization_storage.py -v 2>&1 | tee /tmp/a2-storage-focused.log. Result: Ran 24 tests in 0.537s; OK. Subsequent grep -nE 'ResourceWarning|Exception ignored' /tmp/a2-storage-focused.log returned no matches. Final git status --short not visible; do not assert clean post-run tree until confirmed. Screenshot observed in conversation, not archived in repository.

All 24 named tests reported ok, including exact scope, principal isolation, denial precedence, founder non-bypass, foreign resource/permission rejection, system issuer rejection, stable and retired resource identity, fixture bounds, schema validation, transaction requirement, persistence and constraint settings. These are disposable registry fixtures with synthetic eligibility flags and a single test.resource.change action, not an operational grant writer or authoritative execution engine.

Prior full regression observed 528/528; expected future aggregate 552, not yet executed. No new mutation campaign executed. Next engineering slice: session incarnation and transaction-bound validation, then fixed synthetic mutation plus atomic audit; review storage constraints and malformed-data cases before activation. No production deployment, main merge, remote exposure, real privileges or First Contact changes.

The Network Remembers. HONK!
