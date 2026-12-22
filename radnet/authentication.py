"""A1.2 trusted-local password proof, not a session or authorization grant."""
from dataclasses import dataclass, field
import secrets
import sqlite3

from .credentials import Credentials, derive, valid_verification_record
from .members import MemberError, uid
from .security_generation import SecurityGenerations


@dataclass(frozen=True)
class AuthenticationProof:
    """Internal snapshot result; not a bearer token or standalone authority."""
    station_uuid: str
    member_uuid: str
    generation: bytes = field(repr=False)


class Authentication:
    def __init__(self, members):
        self.members = members
        self.db = members.db
        self.credentials = Credentials(members)
        self.generations = SecurityGenerations(members)

    def _snapshot(self, member, *, propagate_db_error=False):
        # Caller owns a consistent read or write transaction.
        generation = self.generations.current(member, propagate_db_error=propagate_db_error)
        row = self.credentials._verification_record(member)
        if generation is None or not valid_verification_record(row):
            return None
        return generation, tuple(row)

    def prove(self, member, password):
        """Return fresh internal proof or None; never accept an outer transaction."""
        try:
            member = uid(member)
            if self.db.in_transaction:
                return None
            self.db.execute("BEGIN")
            try:
                before = self._snapshot(member)
            finally:
                self.db.rollback()
            if before is None:
                return None
            generation, record = before
            if not secrets.compare_digest(derive(password, record[1]), record[2]):
                return None
            with self.members.transaction():
                if self._snapshot(member) != before:
                    return None
                proof = AuthenticationProof(self.members.station_uuid, member, generation)
            # Publish only after transaction completion.
            return proof
        except (MemberError, sqlite3.Error, ValueError, TypeError, MemoryError, OverflowError):
            return None

    # A1.3 must revalidate the generation and eligibility at session admission.
    # A proof object is intentionally not an accepted input to a public session API.
    # No authorization operation may rely on this snapshot alone.
