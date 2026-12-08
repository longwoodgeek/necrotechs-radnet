"""Selected A1.2 proof mutations; disposable Git archive copies only."""
import security_mutation_audit as audit

CASES = [
    ("password verification", "radnet/authentication.py",
     "if not secrets.compare_digest(derive(password, record[1]), record[2]):",
     "if False:",
     "test_authentication.py", "test_invalid_password_and_identity"),
    ("security generation recheck", "radnet/authentication.py",
     "if self._snapshot(member) != before:",
     "if (current := self._snapshot(member)) is None or current[1] != before[1]:",
     "test_authentication.py", "test_lock_unlock_during_derivation"),
    ("complete final snapshot recheck", "radnet/authentication.py",
     "if self._snapshot(member) != before:",
     "if False:",
     "test_authentication.py", "test_revocation_during_derivation"),
    ("unrelated change isolation", "radnet/authentication.py",
     "if self._snapshot(member) != before:",
     "if True:",
     "test_authentication.py", "test_unrelated_change_does_not_reject"),
    ("rollback preservation", "radnet/authentication.py",
     "if self._snapshot(member) != before:",
     "if True:",
     "test_authentication.py", "test_rollback_does_not_reject"),
    ("dependency revalidation", "radnet/security_generation.py",
     "                self._validate_dependencies()\n                self._validate()",
     "                self._validate()",
     "test_authentication.py", "test_schema_damage_during_derivation"),
    ("proof generation representation", "radnet/authentication.py",
     "generation: bytes = field(repr=False)",
     "generation: bytes = field(repr=True)",
     "test_authentication.py", "test_valid_proof_identity_and_no_secret_repr"),
]

if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
