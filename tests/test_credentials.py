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
