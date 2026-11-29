import unittest
import tempfile
import sqlite3
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from radnet.members import Members, MemberError

class TestMembers(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'members.sqlite3'
        self.station=str(uuid.uuid4())
        self.m=Members.initialize(self.path,self.station)
        self.f=self.m.provision_sysop('sysop','Founder')
    def tearDown(self):
        self.m.close()
        self.temp.cleanup()
    def member(self): return self.m.allocate('one','One')
    def test_founder(self): self.assertEqual(self.m.by_number(0)['member_uuid'],self.f)
    def test_first(self): self.assertEqual(self.m.get(self.member())['member_number'],1)
    def test_second(self):
        self.member(); self.assertEqual(self.m.get(self.m.allocate('two','Two'))['member_number'],2)
    def test_goose(self): self.assertEqual(self.m.get(self.m.register_system(-1,'Geese'))['identity_type'],'system')
    def test_system_positive(self):
        with self.assertRaises(MemberError): self.m.register_system(1,'Bad')
    def test_system_zero(self):
        with self.assertRaises(MemberError): self.m.register_system(0,'Bad')
    def test_system_duplicate(self):
        self.m.register_system(-1,'Geese')
        with self.assertRaises(sqlite3.IntegrityError): self.m.register_system(-1,'Other')
    def test_duplicate_founder(self):
        with self.assertRaises(sqlite3.IntegrityError): self.m.provision_sysop('other','Other')
    def test_duplicate_login(self):
        self.member()
        with self.assertRaises(sqlite3.IntegrityError): self.m.allocate('ONE','Other')
    def test_failed_allocation_rollback(self):
        self.member()
        with self.assertRaises(sqlite3.IntegrityError): self.m.allocate('one','Other')
        self.assertEqual(self.m.get(self.m.allocate('two','Two'))['member_number'],2)
    def test_bad_login(self):
        with self.assertRaises(MemberError): self.m.allocate('bad name','Bad')
    def test_missing_login(self):
        with self.assertRaises(MemberError): self.m.allocate(None,'Bad')
    def test_display_control(self):
        with self.assertRaises(MemberError): self.m.allocate('bad','Bad\x1b')
    def test_station_mismatch(self):
        with self.assertRaises(MemberError): Members(self.path,str(uuid.uuid4()))
    def test_missing_db(self):
        p=self.path.with_name('missing')
        with self.assertRaises(sqlite3.OperationalError): Members(p,self.station)
        self.assertFalse(p.exists())
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError): Members.initialize(self.path,self.station)
    def test_reopen(self):
        a=self.member(); self.m.close(); self.m=Members(self.path,self.station)
        self.assertEqual(self.m.by_number(1)['member_uuid'],a)
        self.assertEqual(self.m.get(self.m.allocate('two','Two'))['member_number'],2)
    def test_lock_independent(self):
        a=self.member(); self.m.suspend(a); self.m.lock(a); self.m.lock(a,False)
        self.assertEqual(self.m.get(a)['account_status'],'suspended')
    def test_suspend_independent(self):
        a=self.member(); self.m.lock(a); self.m.suspend(a); self.m.suspend(a,False)
        self.assertEqual(self.m.get(a)['security_locked'],1)
    def test_revocation(self):
        a=self.member(); self.m.revoke(a)
        with self.assertRaises(MemberError): self.m.suspend(a,False)
    def test_no_reuse(self):
        a=self.member(); self.m.revoke(a); self.m.obscure(a)
        self.assertEqual(self.m.get(self.m.allocate('two','Two'))['member_number'],2)
    def test_retired_login(self):
        a=self.member(); self.m.revoke(a); self.m.obscure(a)
        with self.assertRaises(sqlite3.IntegrityError): self.m.allocate('one','Other')
    def test_obscure(self):
        a=self.member(); self.m.revoke(a); self.m.obscure(a)
        self.assertIsNone(self.m.get(a)['display_name'])
    def test_obscure_active(self):
        with self.assertRaises(MemberError): self.m.obscure(self.member())
    def test_display_change(self):
        a=self.member(); self.m.set_display(a,'New'); self.assertEqual(self.m.get(a)['display_name'],'New')
    def test_recognitions(self):
        a=self.member()
        for title in ['Pioneer','Founder']: self.m.recognize(a,'service',title,'Thanks',self.f)
        self.m.suspend(a); self.assertEqual(len(self.m.recognitions(a)),2)
    def test_recognition_erasure(self):
        a=self.member(); self.m.recognize(a,'service','Pioneer','Thanks',self.f); self.m.revoke(a); self.m.obscure(a)
        self.assertEqual(self.m.recognitions(a),[])
    def test_no_identity_delete(self):
        with self.assertRaises(sqlite3.IntegrityError): self.m.db.execute('DELETE FROM identities')
    def test_immutable_number(self):
        with self.assertRaises(sqlite3.IntegrityError): self.m.db.execute('UPDATE identities SET member_number=99')
    def test_system_login(self):
        a=self.m.register_system(-1,'Geese')
        with self.assertRaises(sqlite3.IntegrityError): self.m.db.execute('UPDATE member_profiles SET login_name=\'sysop\' WHERE member_uuid=?',(a,))
    def test_concurrent(self):
        def worker(i):
            m=Members(self.path,self.station)
            try: return m.get(m.allocate(f'user{i}',f'User {i}'))['member_number']
            finally: m.close()
        with ThreadPoolExecutor(max_workers=8) as pool: numbers=list(pool.map(worker,range(32)))
        self.assertEqual(sorted(numbers),list(range(1,33)))
    def test_founder_protected(self):
        with self.assertRaises(MemberError): self.m.revoke(self.f)
    def test_private_login_not_returned(self): self.assertNotIn('login_name',self.m.get(self.f))
    def test_counter_inconsistent(self):
        self.member(); self.m.db.execute('UPDATE registry_metadata SET next_member_number=1'); self.m.db.commit()
        with self.assertRaises(MemberError): self.m.allocate('two','Two')
