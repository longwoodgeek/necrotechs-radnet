"""A1.3 capacity and concurrent admission qualification with disposable registries."""
import tempfile
import threading
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from radnet.authentication import Authentication
from radnet.credentials import Credentials
from radnet.members import Members
from radnet.security_generation import SecurityGenerations
from radnet.sessions import Sessions


class SessionCapacityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.password = "synthetic test passphrase"

    def station(self, filename):
        path = self.root / filename
        station = str(uuid.uuid4())
        m = Members.initialize(path, station)
        self.addCleanup(m.close)
        founder = m.provision_sysop("founder", "Founder")
        c = Credentials(m)
        c.initialize()
        c.enroll(founder, self.password)
        SecurityGenerations(m).initialize()
        s = Sessions(path, station)
        self.addCleanup(s.close)
        return m, s, founder

    def login(self, s, member):
        context = s.connection()
        handle = s.login(context, member, self.password)
        self.assertIsInstance(handle, bytes)
        self.assertEqual(len(handle), 32)
        return context, handle

    def test_full_process_capacity_32_and_33(self):
        m, s, founder = self.station("alpha.db")
        members = [founder]
        for i in range(8):
            member = m.allocate("member"+str(i), "Member "+str(i))
            Credentials(m).enroll(member, self.password)
            members.append(member)
        entries = [(member, self.login(s, member)) for member in members[:8] for _ in range(4)]
        self.assertEqual(len({entry[1][1] for entry in entries}), 32)
        with patch.object(Authentication, "prove", autospec=True) as proof:
            self.assertIsNone(s.login(s.connection(), members[8], self.password))
            proof.assert_not_called()
        for member, entry in entries:
            self.assertEqual(s.validate(*entry), member)
        self.assertTrue(s.logout(*entries[0][1]))
        self.login(s, members[8])

    def test_station_local_capacity_same_member_uuid(self):
        a, sa, member = self.station("alpha.db")
        b, sb, _ = self.station("bravo.db")
        # Synthetic imported identity fixture only: federation is not implemented.
        with b.transaction():
            b.db.execute("INSERT INTO login_reservations VALUES('imported')")
            b.db.execute("INSERT INTO identities VALUES(?,1,'human','active',0,'synthetic',NULL)", (member,))
            b.db.execute("INSERT INTO member_profiles VALUES(?, 'imported', 'Imported', ?)", (member,a.station_uuid))
            b.db.execute("UPDATE registry_metadata SET next_member_number=2")
        Credentials(b).enroll(member,self.password)
        alpha = [self.login(sa,member) for _ in range(2)]
        bravo = [self.login(sb,member) for _ in range(3)]
        self.assertIsNone(sb.validate(alpha[0][0],alpha[0][1]))
        self.assertIsNone(sa.validate(bravo[0][0],bravo[0][1]))
        alpha.extend(self.login(sa,member) for _ in range(2))
        bravo.append(self.login(sb,member))
        for registry, entries in ((sa,alpha),(sb,bravo)):
            self.assertIsNone(registry.login(registry.connection(),member,self.password))
            for entry in entries:
                self.assertEqual(registry.validate(*entry),member)

    def test_simultaneous_final_member_slot(self):
        self.race(False)

    def test_simultaneous_final_process_slot(self):
        self.race(True)

    def race(self, global_limit):
        m,s,member = self.station("race.db")
        if global_limit:
            s.close()
            s = Sessions(s.path,s.station,per_member=2,capacity=2)
            self.addCleanup(s.close)
            other = m.allocate("other","Other")
            Credentials(m).enroll(other,self.password)
            existing = [self.login(s,member)]
            candidates = (member,other)
        else:
            existing = [self.login(s,member) for _ in range(3)]
            candidates = (member,member)
        entered = threading.Event()
        release = threading.Event()
        finished = threading.Event()
        original = Authentication.prove
        contexts = [s.connection(),s.connection()]
        results = {}
        errors = []
        def hold(auth, identity, password):
            proof = original(auth,identity,password)
            entered.set()
            if not release.wait(20):
                raise RuntimeError("admission test timeout")
            return proof
        def attempt(index):
            try:
                results[index] = s.login(contexts[index],candidates[index],self.password)
            except BaseException as exc:
                errors.append(exc)
            finally:
                if index == 1:
                    finished.set()
        first = threading.Thread(target=attempt,args=(0,),daemon=True)
        second = threading.Thread(target=attempt,args=(1,),daemon=True)
        with patch.object(Authentication,"prove",hold):
            first.start()
            try:
                self.assertTrue(entered.wait(20))
                second.start()
                self.assertTrue(finished.wait(10),"registry lock held across proof or reservation bypass")
                self.assertIsNone(results.get(1))
            finally:
                release.set()
                first.join(30)
                if second.ident is not None:
                    second.join(30)
        self.assertFalse(first.is_alive())
        self.assertFalse(second.is_alive())
        self.assertEqual(errors,[])
        self.assertIsInstance(results.get(0),bytes)
        self.assertEqual(s.validate(contexts[0],results[0]),candidates[0])
        for entry in existing:
            self.assertEqual(s.validate(*entry),member)

    def test_close_during_pending_proof(self):
        m,s,member = self.station("close.db")
        original = Authentication.prove
        def close(auth,identity,password):
            proof = original(auth,identity,password)
            self.assertIsNotNone(proof)
            s.close()
            return proof
        with patch.object(Authentication,"prove",close):
            self.assertIsNone(s.login(s.connection(),member,self.password))
        self.assertIsNone(s.connection())
        replacement = Sessions(s.path,s.station)
        self.addCleanup(replacement.close)
        self.login(replacement,member)
