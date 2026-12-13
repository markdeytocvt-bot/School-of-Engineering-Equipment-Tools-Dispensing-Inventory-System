import sys,unittest,tempfile,sqlite3,zipfile
from pathlib import Path
from datetime import date,timedelta
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from services.inventory import Inventory
from main import InstanceLock
class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.s=Inventory(self.root/'data',seed=False)
        self.s.create_user('admin','Admin','Admin','adminPass1'); self.s.login('admin','adminPass1')
        for uid in ('a','b','c'): self.s.create_user(uid,uid.upper(),'Student','studentPass1')
        self.photo=self.root/'fixture.png'; Image.new('RGB',(100,100),'white').save(self.photo)
        self.fields=dict(name='Oscilloscope',category='Electrical',manufacturer='Test',model='T1',serial='SER1',quantity='1',condition='Good',location='Cabinet 1',acquired=date.today().isoformat()); self.iid=self.s.add_item(self.fields,str(self.photo)); self.due=(date.today()+timedelta(days=2)).isoformat()
    def tearDown(self): self.s.close(); self.tmp.cleanup()
    def test_photo_search_delete(self):
        i=self.s.ids.get(self.iid); self.assertTrue((self.s.root/'images'/i['image']).exists()); self.assertTrue((self.s.root/'thumbnails'/i['image']).exists()); self.assertEqual(self.s.search('osc')[0]['id'],self.iid); self.assertEqual(self.s.search(self.iid)[0]['serial'],'SER1'); self.assertEqual(self.s.search('SER1')[0]['id'],self.iid); self.assertEqual(len(self.s.search(category='electrical')),1); self.assertEqual(self.s.search(category='invalid'),[]); self.assertRaises(ValueError,self.s.add_item,self.fields,str(self.photo)); self.s.replace_image(self.iid,str(self.photo)); self.assertFalse((self.s.root/'images'/i['image']).exists()); self.s.delete_item(self.iid); self.assertEqual(self.s.search(),[])
    def test_fifo_undo(self):
        self.s.borrow(self.iid,'a','Lab',self.due); self.s.borrow(self.iid,'b','Lab',self.due); self.s.borrow(self.iid,'c','Lab',self.due); self.assertEqual(self.s.ids.get(self.iid)['available'],0); self.assertEqual([r['status'] for r in self.s.waitlist()],['Queued','Queued']); loan=self.s.active()[0]['id']; self.s.return_loan(loan,'Good'); self.assertEqual([r['status'] for r in self.s.waitlist()],['Ready','Queued']); self.s.undo_return(); self.assertEqual(len(self.s.active()),1); self.assertEqual([r['status'] for r in self.s.waitlist()],['Queued','Queued']); self.s.return_loan(loan,'Good'); self.s.borrow(self.iid,'b','Lab',self.due); self.assertRaises(ValueError,self.s.undo_return); self.assertEqual(self.s.active()[0]['user_id'],'b'); self.s.return_loan(self.s.active()[0]['id'],'Good'); self.assertEqual(self.s.waitlist()[0]['user_id'],'c')
    def test_roles_and_reserve(self):
        self.assertFalse(self.s.login('a','wrong')); self.assertTrue(self.s.login('a','studentPass1')); self.assertRaises(PermissionError,self.s.delete_item,self.iid); self.assertRaises(PermissionError,self.s.borrow,self.iid,'b','Lab',self.due); self.assertEqual(self.s.borrow(self.iid,'a','Lab',self.due,True),'Ready reservation'); self.s.login('b','studentPass1'); self.assertEqual(self.s.waitlist(),[]); self.s.borrow(self.iid,'b','Lab',self.due); self.s.login('a','studentPass1'); self.s.borrow(self.iid,'a','Lab',self.due); self.assertEqual(len(self.s.active()),1); self.s.login('b','studentPass1'); self.assertEqual(self.s.active(),[])
    def test_backup_reports_overdue(self):
        self.s.borrow(self.iid,'a','Lab',self.due); self.s.db.execute("UPDATE loans SET due='2020-01-01'"); self.s.db.commit(); self.s.rebuild(); self.assertEqual(len(self.s.overdue()),1); self.s.export('inventory',str(self.root/'i.csv')); self.s.export('history',str(self.root/'h.csv')); self.assertIn('Oscilloscope',(self.root/'i.csv').read_text(encoding='utf-8-sig')); self.assertIn('2020-01-01',(self.root/'h.csv').read_text(encoding='utf-8-sig')); backup=self.root/'b.zip'; self.s.backup(str(backup)); self.s.return_loan(self.s.active()[0]['id'],'Lost'); self.assertEqual(self.s.ids.get(self.iid)['quantity'],0); self.s.restore(str(backup)); self.assertIsNone(self.s.user); self.s.login('admin','adminPass1'); self.assertEqual(len(self.s.active()),1); self.assertEqual(self.s.ids.get(self.iid)['quantity'],1)
        bad=self.root/'bad.zip'
        with zipfile.ZipFile(bad,'w') as z: z.writestr('../oops','bad'); z.writestr('inventory.db','bad')
        self.assertRaises(ValueError,self.s.restore,str(bad)); self.assertEqual(len(self.s.active()),1)
    def test_damaged_and_persistence(self):
        self.s.borrow(self.iid,'a','Lab',self.due); self.s.return_loan(self.s.active()[0]['id'],'Damaged'); self.assertEqual(self.s.ids.get(self.iid)['available'],0); self.assertEqual(self.s.ids.get(self.iid)['condition'],'Damaged'); self.s.close(); self.s=Inventory(self.root/'data',seed=False); self.s.login('admin','adminPass1'); self.s.undo_return(); self.assertEqual(len(self.s.active()),1); self.assertEqual(self.s.ids.get(self.iid)['condition'],'Good'); self.assertEqual(self.s.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
    def test_lock(self):
        l=InstanceLock(self.root/'lock')
        try: self.assertRaises(RuntimeError,InstanceLock,self.root/'lock')
        finally: l.close()
        l=InstanceLock(self.root/'lock'); l.close()
