import unittest, tempfile, uuid
from pathlib import Path
from app.core import Store, qty, fmt
from app.reports import generate

class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'db.sqlite3'; self.s=Store(self.path)
        self.s.create_user('admin','password123','admin'); self.a=self.s.login('admin','password123')
        self.s.category(self.a,'Test'); self.cat=self.s.rows("SELECT id FROM categories WHERE name='Test'")[0][0]
        self.s.product(self.a,'Thon',self.cat,'Paquet','2'); self.p=self.s.rows('SELECT id FROM products')[0][0]
    def tearDown(self): self.s.db.close(); self.tmp.cleanup()
    def move(self,k,n,token=None): self.s.move(self.a,self.p,k,n,token or uuid.uuid4().hex)
    def balance(self): return self.s.rows('SELECT quantity FROM products')[0][0]
    def test_stock_alerts_history(self):
        self.move('IN','4'); self.move('OUT','2'); self.assertEqual(self.balance(),2000)
        self.move('OUT','2'); self.assertEqual(self.balance(),0)
        with self.assertRaisesRegex(ValueError,'insufficient'): self.move('OUT','1')
        self.move('IN','3.125'); self.assertEqual(self.balance(),3125); self.assertEqual(len(self.s.rows('SELECT * FROM movements')),4)
    def test_duplicate(self):
        self.move('IN','1','same')
        with self.assertRaisesRegex(ValueError,'duplicate'): self.move('IN','1','same')
        self.assertEqual(self.balance(),1000)
    def test_permissions(self):
        self.s.create_user('employee','password123','employee',self.a); e=self.s.login('employee','password123')
        with self.assertRaisesRegex(ValueError,'permission'): self.s.category(e,'No')
        with self.assertRaisesRegex(ValueError,'limit'): self.s.create_user('third','password123','employee',self.a)
        with self.assertRaisesRegex(ValueError,'permission'): generate(self.s,e,Path(self.tmp.name)/'no.pdf','Complete inventory','','',lambda a,b:b)
    def test_backup_restore_restart(self):
        self.move('IN','4'); backup=Path(self.tmp.name)/'backup.sqlite3'; self.s.backup(self.a,backup); self.move('OUT','2'); self.s.restore(self.a,backup); self.assertEqual(self.balance(),4000)
        self.s.db.close(); self.s=Store(self.path); self.assertEqual(self.balance(),4000)
    def test_rollback(self):
        self.s.db.execute("CREATE TRIGGER fail BEFORE INSERT ON movements BEGIN SELECT RAISE(ABORT,'fail'); END")
        with self.assertRaises(Exception): self.move('IN','1')
        self.assertEqual(self.balance(),0)
    def test_pdf(self):
        self.move('IN','1'); p=Path(self.tmp.name)/'report.pdf'; generate(self.s,self.a,p,'Complete inventory','','',lambda a,b:b); self.assertTrue(p.read_bytes().startswith(b'%PDF'))
    def test_language(self):
        self.s.setsetting(self.a,'language','en'); self.assertEqual(self.s.setting('language'),'en')
    def test_qty(self):
        self.assertEqual(fmt(qty('1.25')),'1.25')
        for n in ['-1','NaN','Infinity','0.0001']:
            with self.assertRaises(ValueError): qty(n)
    def test_reversal(self):
        self.move('IN','4'); r=self.s.rows('SELECT id FROM movements')[0][0]; self.s.move(self.a,self.p,'OUT','4',uuid.uuid4().hex,'mistake',reversal=r); self.assertEqual(self.balance(),0)
        with self.assertRaises(ValueError): self.s.move(self.a,self.p,'OUT','4',uuid.uuid4().hex,'again',reversal=r)
if __name__=='__main__': unittest.main()
