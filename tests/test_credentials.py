import tempfile
import unittest
import uuid
import sqlite3
from pathlib import Path
from radnet.members import Members, MemberError
from radnet.credentials import Credentials, derive

class TestCredentials(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'members.db'
        self.station=str(uuid.uuid4())
        self.m=Members.initialize(self.path,self.station)
        self.addCleanup(self.m.close)
        self.f=self.m.provision_sysop('sysop','Founder')
        self.c=Credentials(self.m)
        self.c.initialize()
        self.p='a long test passphrase'
    def row(self, member):
        return self.m.db.execute('SELECT * FROM credentials_v1 WHERE member_uuid=?',(member,)).fetchone()
    def test_enroll(self):
        self.c.enroll(self.f,self.p)
        r=self.row(self.f)
        self.assertEqual(r['digest'],derive(self.p,r['salt']))
        self.assertEqual(r['algorithm'],'scrypt-v1')
    def test_unique_salts(self):
        a=self.m.allocate('one','One')
        self.c.enroll(a,self.p); self.c.enroll(self.f,self.p)
        self.assertNotEqual(self.row(a)['salt'],self.row(self.f)['salt'])
        self.assertNotEqual(self.row(a)['digest'],self.row(self.f)['digest'])
    def test_unknown(self):
        with self.assertRaises(MemberError): self.c.enroll(str(uuid.uuid4()),self.p)
    def test_goose(self):
        with self.assertRaises(MemberError): self.c.enroll(self.m.register_system(-1,'Goose'),self.p)
    def test_locked(self):
        self.m.lock(self.f)
        with self.assertRaises(MemberError): self.c.enroll(self.f,self.p)
    def test_suspended(self):
        a=self.m.allocate('one','One'); self.m.suspend(a)
        with self.assertRaises(MemberError): self.c.enroll(a,self.p)
    def test_revoked(self):
        a=self.m.allocate('one','One'); self.c.enroll(a,self.p); self.m.revoke(a)
        self.assertIsNone(self.row(a))
        with self.assertRaises(MemberError): self.c.enroll(a,self.p)
    def test_duplicate(self):
        self.c.enroll(self.f,self.p); before=tuple(self.row(self.f))
        with self.assertRaises(MemberError): self.c.enroll(self.f,self.p+'2')
        self.assertEqual(tuple(self.row(self.f)),before)
    def test_short(self):
        with self.assertRaises(MemberError): self.c.enroll(self.f,'HONK')
    def test_idempotent(self):
        self.c.enroll(self.f,self.p); before=tuple(self.row(self.f)); self.c.initialize()
        self.assertEqual(tuple(self.row(self.f)),before)
        self.assertEqual(self.m.by_number(0)['member_uuid'],self.f)
    def test_direct_system_insert(self):
        a=self.m.register_system(-1,'Goose')
        with self.assertRaises(sqlite3.IntegrityError):
            with self.m.transaction():
                self.m.db.execute('INSERT INTO credentials_v1 VALUES(?,?,?,?,?)',(a,'scrypt-v1',bytes(32),bytes(32),'test'))
    def test_reopen(self):
        self.c.enroll(self.f,self.p)
        m=Members(self.path,self.station)
        try:
            self.assertEqual(m.db.execute('SELECT member_uuid FROM credentials_v1').fetchone()[0],self.f)
        finally: m.close()

    def test_verify_correct(self):
        self.c.enroll(self.f,self.p)
        self.assertTrue(self.c.verify(self.f,self.p))
    def test_verify_wrong(self):
        self.c.enroll(self.f,self.p)
        self.assertFalse(self.c.verify(self.f,self.p+'wrong'))
    def test_verify_unknown(self):
        self.assertFalse(self.c.verify(str(uuid.uuid4()),self.p))
        self.assertFalse(self.c.verify('imaginary',self.p))
    def test_verify_goose(self):
        self.assertFalse(self.c.verify(self.m.register_system(-1,'Goose'),self.p))
    def test_verify_missing(self):
        self.assertFalse(self.c.verify(self.f,self.p))
    def test_verify_locked_founder(self):
        self.c.enroll(self.f,self.p); self.m.lock(self.f)
        self.assertFalse(self.c.verify(self.f,self.p))
    def test_verify_suspended(self):
        a=self.m.allocate('one','One'); self.c.enroll(a,self.p); self.m.suspend(a)
        self.assertFalse(self.c.verify(a,self.p))
    def test_verify_revoked(self):
        a=self.m.allocate('one','One'); self.c.enroll(a,self.p); self.m.revoke(a)
        self.assertFalse(self.c.verify(a,self.p))
    def test_verify_busy(self):
        from radnet.credentials import _SLOT
        self.c.enroll(self.f,self.p)
        self.assertTrue(_SLOT.acquire(blocking=False))
        try: self.assertFalse(self.c.verify(self.f,self.p))
        finally: _SLOT.release()
    def test_verify_lock_during_hash(self):
        from unittest.mock import patch
        self.c.enroll(self.f,self.p)
        def changed(password,salt):
            result=derive(password,salt); self.m.lock(self.f); return result
        with patch('radnet.credentials.derive',side_effect=changed):
            self.assertFalse(self.c.verify(self.f,self.p))
    def test_verify_removed_during_hash(self):
        from unittest.mock import patch
        self.c.enroll(self.f,self.p)
        def changed(password,salt):
            result=derive(password,salt)
            with self.m.transaction():
                self.m.db.execute('DELETE FROM credentials_v1 WHERE member_uuid=?',(self.f,))
            return result
        with patch('radnet.credentials.derive',side_effect=changed):
            self.assertFalse(self.c.verify(self.f,self.p))
    def test_verify_malformed_record(self):
        self.c.enroll(self.f,self.p)
        with self.m.transaction():
            self.m.db.execute('DROP TRIGGER credential_immutable_v1')
            self.m.db.execute('UPDATE credentials_v1 SET salt=? WHERE member_uuid=?',('x'*32,self.f))
        self.assertFalse(self.c.verify(self.f,self.p))

    def test_replace_correct(self):
        self.c.enroll(self.f,self.p)
        self.assertTrue(self.c.replace_password(self.f,self.p,self.p+' new'))
    def test_replace_old_rejected(self):
        self.c.enroll(self.f,self.p)
        self.assertTrue(self.c.replace_password(self.f,self.p,self.p+' new'))
        self.assertFalse(self.c.verify(self.f,self.p))
    def test_replace_new_accepted(self):
        self.c.enroll(self.f,self.p)
        self.assertTrue(self.c.replace_password(self.f,self.p,self.p+' new'))
        self.assertTrue(self.c.verify(self.f,self.p+' new'))
    def test_replace_wrong(self):
        self.c.enroll(self.f,self.p); before=tuple(self.row(self.f))
        self.assertFalse(self.c.replace_password(self.f,self.p+' wrong',self.p+' new'))
        self.assertEqual(tuple(self.row(self.f)),before)
    def test_replace_invalid_new(self):
        self.c.enroll(self.f,self.p); before=tuple(self.row(self.f))
        self.assertFalse(self.c.replace_password(self.f,self.p,'HONK'))
        self.assertEqual(tuple(self.row(self.f)),before)
    def test_replace_locked_founder(self):
        self.c.enroll(self.f,self.p); self.m.lock(self.f)
        before=tuple(self.row(self.f))
        self.assertFalse(self.c.replace_password(self.f,self.p,self.p+' new'))
        self.assertEqual(tuple(self.row(self.f)),before)
        self.assertEqual(self.m.get(self.f)['security_locked'],1)
    def test_replace_suspended(self):
        a=self.m.allocate('one','One'); self.c.enroll(a,self.p); self.m.suspend(a)
        before=tuple(self.row(a))
        self.assertFalse(self.c.replace_password(a,self.p,self.p+' new'))
        self.assertEqual(tuple(self.row(a)),before)
    def test_replace_revoked(self):
        a=self.m.allocate('one','One'); self.c.enroll(a,self.p); self.m.revoke(a)
        self.assertFalse(self.c.replace_password(a,self.p,self.p+' new'))
        self.assertIsNone(self.row(a))
    def test_replace_system(self):
        a=self.m.register_system(-1,'Goose')
        self.assertFalse(self.c.replace_password(a,self.p,self.p+' new'))
        self.assertIsNone(self.row(a))
    def test_replace_rollback(self):
        self.c.enroll(self.f,self.p); before=tuple(self.row(self.f))
        with self.m.transaction():
            self.m.db.execute("CREATE TRIGGER fail_replace BEFORE INSERT ON credentials_v1 BEGIN SELECT RAISE(ABORT,'test failure'); END")
        self.assertFalse(self.c.replace_password(self.f,self.p,self.p+' new'))
        self.assertEqual(tuple(self.row(self.f)),before)
        self.assertTrue(self.c.verify(self.f,self.p))
    def test_replace_stale(self):
        from unittest.mock import patch
        self.c.enroll(self.f,self.p)
        other=Members(self.path,self.station)
        self.addCleanup(other.close)
        def changed(password,salt):
            result=derive(password,salt)
            if password==self.p+' new':
                with other.transaction():
                    other.db.execute('DELETE FROM credentials_v1 WHERE member_uuid=?',(self.f,))
                    other.db.execute('INSERT INTO credentials_v1 VALUES(?,?,?,?,?)',(self.f,'scrypt-v1',bytes(32),derive(self.p+' other',bytes(32)),'other'))
            return result
        with patch('radnet.credentials.derive',side_effect=changed):
            self.assertFalse(self.c.replace_password(self.f,self.p,self.p+' new'))
        self.assertTrue(self.c.verify(self.f,self.p+' other'))
    def test_replace_identity_preserved(self):
        self.c.enroll(self.f,self.p)
        self.m.recognize(self.f,'test','Test','Citation',self.f)
        before=self.m.get(self.f); awards=self.m.recognitions(self.f)
        self.assertTrue(self.c.replace_password(self.f,self.p,self.p+' new'))
        self.assertEqual(self.m.get(self.f),before)
        self.assertEqual(self.m.recognitions(self.f),awards)
