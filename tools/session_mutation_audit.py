"""Selected A1.3 session mutations; disposable Git archives only."""
import security_mutation_audit as audit

CASES = [
    ("member capacity", "radnet/sessions.py",
     "+ sum(p[0] == member for p in self._pending.values()) < self.per_member)",
     "+ sum(p[0] == member for p in self._pending.values()) < self.capacity)",
     "test_sessions.py", "test_four_sessions_fifth_denied"),
    ("process capacity", "radnet/sessions.py",
     "and len(self._sessions) + len(self._pending) < self.capacity",
     "and True",
     "test_sessions.py", "test_reduced_process_capacity"),
    ("logout ownership", "radnet/sessions.py",
     "if session is None or session.context is not context:\n                return False",
     "if session is None:\n                return False",
     "test_sessions.py", "test_wrong_context_cannot_use_or_logout"),
    ("idle boundary", "radnet/sessions.py",
     "if now >= min(session.idle, session.absolute):",
     "if now > min(session.idle, session.absolute):",
     "test_sessions.py", "test_idle_exact_boundary"),
    ("generation validation", "radnet/sessions.py",
     "if generation != current.generation:",
     "if False:",
     "test_sessions.py", "test_lock_unlock_invalidates_all_four"),
    ("admission freshness", "radnet/sessions.py",
     "snapshot is None or snapshot[0] != proof.generation",
     "snapshot is None",
     "test_sessions.py", "test_stale_proof_between_proof_and_admission"),
    ("handle collision", "radnet/sessions.py",
     "if handle in self._sessions:",
     "if False:",
     "test_sessions.py", "test_handle_collision_preserves_existing_session"),
    ("pending member reservation", "radnet/sessions.py",
     "+ sum(p[0] == member for p in self._pending.values()) < self.per_member)",
     "< self.per_member)",
     "test_sessions_capacity.py", "test_simultaneous_final_member_slot"),
    ("pending process reservation", "radnet/sessions.py",
     "and len(self._sessions) + len(self._pending) < self.capacity",
     "and len(self._sessions) < self.capacity",
     "test_sessions_capacity.py", "test_simultaneous_final_process_slot"),
]
if __name__ == "__main__":
    audit.CASES = CASES
    raise SystemExit(audit.main())
