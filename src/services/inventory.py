"""Business rules; database writes commit before indexes are rebuilt."""
from pathlib import Path
from datetime import date,datetime
import os, sqlite3, hashlib, hmac, secrets, uuid, logging, csv, zipfile, tempfile, shutil, time
from contextlib import contextmanager
from PIL import Image
from db.db_manager import connect
from dsa.hash_table import HashTable
from dsa.avl_tree import AVLTree
from dsa.trie import Trie
from dsa.queue import Queue
from dsa.stack import Stack
from dsa.min_heap import MinHeap
from dsa.linked_list import LinkedList
from dsa.merge_sort import merge_sort
from dsa.binary_search import binary_search
from models.item import FIELDS, CONDITIONS

def data_path() -> Path:
    """Resolve per-user writable data directory; O(1)."""
    return Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local'/'share'))/'EngInventory'

def now() -> str:
    """Local ISO timestamp; O(1)."""
    return datetime.now().isoformat(timespec='seconds')

def password_digest(password: str,salt: str) -> str:
    """PBKDF2-HMAC-SHA256, 600,000 iterations; fixed work per password length."""
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

class Inventory:
    def __init__(self, root: Path, seed: bool=True):
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
        for d in ('images','thumbnails','backups','logs'): (self.root/d).mkdir(exist_ok=True)
        self.log=logging.getLogger('inventory.'+str(self.root)); self.log.setLevel(logging.INFO); self.log.propagate=False
        if not self.log.handlers:
            h=logging.FileHandler(self.root/'logs/app.log',encoding='utf-8'); h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s')); self.log.addHandler(h)
        self.db=connect(self.root/'inventory.db'); self.user=None
        if seed and not self.db.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            with self.db:
                for i,(name,cat,loc) in enumerate([('Digital Multimeter','Electrical','Lab A / Shelf 1'),('Vernier Caliper','Measurement','Lab B / Cabinet 2'),('Soldering Iron','Electrical','Lab A / Shelf 2'),('Adjustable Wrench','Hand Tools','Workshop / Rack 1')],1):
                    self.db.execute('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(f'EQ-{i:06d}',name,cat,'Sample manufacturer','Sample model',f'DEMO-{i}',2,2,'Good',loc,date.today().isoformat(),''))
                self.db.execute("INSERT INTO settings VALUES('seeded','1')")
        self.rebuild()
    def close(self) -> None:
        """Close database and log handles; O(1)."""
        self.db.close()
        for h in list(self.log.handlers): h.close(); self.log.removeHandler(h)
    def rebuild(self) -> None:
        """Reconstruct all indexes from committed rows; O(n log n + l + w), excluding variable name lengths."""
        self.ids=HashTable(); self.serials=HashTable(); self.tree=AVLTree(); self.category_tree=AVLTree(); self.trie=Trie(); self.queues=HashTable(); self.loans=LinkedList(); self.undo_stack=Stack(); self.categories=[]
        for row in self.db.execute('SELECT * FROM items'):
            item=dict(row); k=item['id']; self.ids.insert(k,item); self.serials.insert(item['serial'].casefold(),item)
            self.tree.insert((item['name'].casefold(),k),item); self.category_tree.insert((item['category'].casefold(),item['name'].casefold(),k),item); self.trie.insert(item['name'],k)
        last=None
        for item in self.category_tree.in_order_traversal():
            c=item['category'].casefold()
            if c!=last: self.categories.append(c); last=c
        for row in self.db.execute('SELECT * FROM loans WHERE returned IS NULL'):
            self.loans.insert(row['id'],dict(row))
        for row in self.db.execute("SELECT * FROM waitlist WHERE status='Queued' ORDER BY id"):
            q=self.queues.get(row['item_id'])
            if q is None: q=Queue(); self.queues.insert(row['item_id'],q)
            q.enqueue(dict(row))
        row=self.db.execute('SELECT * FROM undo WHERE id=1').fetchone()
        if row: self.undo_stack.push(dict(row))
    def first_run(self) -> bool:
        """Check whether account bootstrap is needed; O(1) indexed limit."""
        return self.db.execute('SELECT 1 FROM users LIMIT 1').fetchone() is None
    def _admin(self):
        if not self.user or self.user['role']!='Admin': raise PermissionError('Administrator access required.')
    def _signed(self):
        if not self.user: raise PermissionError('Sign in first.')
    def create_user(self,user_id: str,name: str,role: str,password: str) -> None:
        """Create hashed account; O(log u) database plus PBKDF2."""
        if not self.first_run(): self._admin()
        elif role!='Admin': raise ValueError('First account must be Admin.')
        user_id=user_id.strip(); name=name.strip()
        if not user_id or not name or role not in ('Admin','Student','Faculty') or len(password)<8: raise ValueError('ID, name, role and password (8+ characters) required.')
        salt=secrets.token_hex(16)
        try:
            with self.db: self.db.execute('INSERT INTO users VALUES(?,?,?,?,?)',(user_id,name,role,salt,password_digest(password,salt)))
        except sqlite3.IntegrityError: raise ValueError('User ID already exists.')
        self.log.info('CREATE_USER actor=%s target=%s',self.user['id'] if self.user else 'bootstrap',user_id)
    def login(self,user_id: str,password: str) -> bool:
        """Authenticate using constant-time hash comparison; O(log u) plus PBKDF2."""
        row=self.db.execute('SELECT * FROM users WHERE id=?',(user_id.strip(),)).fetchone()
        if row and hmac.compare_digest(row['password_hash'],password_digest(password,row['salt'])):
            self.user={k:row[k] for k in ('id','name','role')}; return True
        self.user=None; return False
    def get_user(self,user_id: str) -> dict:
        """Resolve borrower; O(log u)."""
        self._signed()
        if self.user['role']!='Admin' and user_id!=self.user['id']: raise PermissionError('You may act only on your own account.')
        row=self.db.execute('SELECT id,name,role FROM users WHERE id=?',(user_id,)).fetchone()
        if not row or row['role']=='Admin': raise ValueError('Select an existing Student or Faculty account.')
        return dict(row)
    @contextmanager
    def _mutation(self,action,item_id):
        self._signed()
        try:
            with self.db: yield
        except Exception:
            self.rebuild(); raise
        self.rebuild(); self.log.info('%s actor=%s item=%s',action,self.user['id'],item_id)
    def _invalidate(self,item_id): self.db.execute('DELETE FROM undo WHERE item_id=?',(item_id,))
    def _image(self,path,item_id):
        p=Path(path)
        if p.suffix.lower() not in ('.jpg','.jpeg','.png') or p.stat().st_size>2*1024*1024: raise ValueError('Choose a JPG/PNG no larger than 2 MB.')
        filename=f'{item_id}_{uuid.uuid4().hex[:8]}'+('.jpg' if p.suffix.lower() in ('.jpg','.jpeg') else '.png')
        try:
            with Image.open(p) as im:
                if im.format not in ('JPEG','PNG') or im.width*im.height>30_000_000: raise ValueError('Unsupported or oversized image.')
                im.load(); thumb=im.convert('RGB'); thumb.thumbnail((96,72)); thumb.save(self.root/'thumbnails'/filename)
            shutil.copyfile(p,self.root/'images'/filename)
        except Exception as exc:
            self._remove_image(filename); raise ValueError('Could not read or copy image: '+str(exc)) from exc
        return filename
    def _remove_image(self,name):
        if name:
            for folder in ('images','thumbnails'):
                try: (self.root/folder/name).unlink(missing_ok=True)
                except OSError: self.log.exception('Image cleanup failed: %s',name)
    def add_item(self,fields: dict,image: str) -> str:
        """Validate and persist item; rebuild O(n log n)."""
        self._admin(); f={k:str(fields.get(k,'')).strip() for k in FIELDS}
        if not all(f.values()) or not image: raise ValueError('All specifications and an actual photo are required.')
        try: qty=int(f['quantity']); acquired=date.fromisoformat(f['acquired'])
        except ValueError: raise ValueError('Quantity must be an integer and date YYYY-MM-DD.')
        if not 1<=qty<=100000 or acquired>date.today() or f['condition'] not in CONDITIONS: raise ValueError('Check quantity, date and condition.')
        if self.serials.contains(f['serial'].casefold()): raise ValueError('Serial number already exists.')
        item_id='EQ-'+uuid.uuid4().hex[:12].upper()
        filename=self._image(image,item_id)
        try:
            with self._mutation('ADD',item_id): self.db.execute('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(item_id,f['name'],f['category'],f['manufacturer'],f['model'],f['serial'],qty,qty if f['condition']!='Damaged' else 0,f['condition'],f['location'],f['acquired'],filename))
        except Exception:
            if not self.db.execute('SELECT 1 FROM items WHERE id=?',(item_id,)).fetchone(): self._remove_image(filename)
            raise
        return item_id
    def replace_image(self,item_id: str,image: str) -> None:
        """Replace actual item photo, remove old files after commit; rebuild O(n log n)."""
        self._admin(); item=self.ids.get(item_id)
        if not item: raise ValueError('Item not found.')
        name=self._image(image,item_id)
        try:
            with self._mutation('REPLACE_IMAGE',item_id): self.db.execute('UPDATE items SET image=? WHERE id=?',(name,item_id))
        except Exception:
            if self.db.execute('SELECT image FROM items WHERE id=?',(item_id,)).fetchone()[0]!=name: self._remove_image(name)
            raise
        self._remove_image(item['image'])
    def delete_item(self,item_id: str) -> None:
        """Delete item without active loans or reservations; rebuild O(n log n)."""
        self._admin(); item=self.ids.get(item_id)
        if not item: raise ValueError('Item not found.')
        if self.db.execute('SELECT 1 FROM loans WHERE item_id=? AND returned IS NULL',(item_id,)).fetchone() or self.db.execute("SELECT 1 FROM waitlist WHERE item_id=? AND status!='Claimed'",(item_id,)).fetchone(): raise ValueError('Cannot delete an item with active loans or reservations.')
        with self._mutation('DELETE',item_id):
            self._invalidate(item_id); self.db.execute('DELETE FROM waitlist WHERE item_id=?',(item_id,)); self.db.execute('DELETE FROM items WHERE id=?',(item_id,))
        self._remove_image(item['image'])
    def search(self,text: str='',category: str='',by_category: bool=False) -> list:
        """Hash exact ID/serial; trie prefix; AVL sorted/range listing. Prefix sorting O(k log k)."""
        start=time.perf_counter(); text=text.strip(); category=category.strip().casefold()
        if category and binary_search(self.categories,category)<0: return []
        if text:
            exact=self.ids.get(text.upper()) or self.serials.get(text.casefold())
            if exact: result=[exact]
            else:
                result=[self.ids.get(k) for k in self.trie.search_prefix(text)]
                result=merge_sort(result,key=lambda i: (i['category'].casefold(),i['name'].casefold(),i['id']) if by_category else (i['name'].casefold(),i['id']))
        elif category: result=self.category_tree.range_query((category,'',''),(category,chr(0x10ffff),chr(0x10ffff)))
        else: result=(self.category_tree if by_category else self.tree).in_order_traversal()
        if category: result=[i for i in result if i['category'].casefold()==category]
        self.log.info('SEARCH records=%d matches=%d duration_ms=%.3f',self.ids.size,len(result),(time.perf_counter()-start)*1000)
        return result
    def borrow(self,item_id: str,user_id: str,purpose: str,due: str,reserve: bool=False) -> str:
        """Borrow or enqueue; FIFO ready holds protected; rebuild O(n log n+l+w)."""
        borrower=self.get_user(user_id); item=self.ids.get(item_id); purpose=purpose.strip()
        if not item or not purpose: raise ValueError('Select an item and enter a purpose.')
        try: due=date.fromisoformat(due).isoformat()
        except ValueError: raise ValueError('Due date must use YYYY-MM-DD.')
        if due<date.today().isoformat(): raise ValueError('Due date cannot be in the past.')
        req=self.db.execute("SELECT * FROM waitlist WHERE item_id=? AND user_id=? AND status!='Claimed'",(item_id,user_id)).fetchone()
        if self.db.execute('SELECT 1 FROM loans WHERE item_id=? AND user_id=? AND returned IS NULL',(item_id,user_id)).fetchone(): raise ValueError('Borrower already has an active loan for this item.')
        if req and req['status']=='Queued': raise ValueError('Borrower is already queued.')
        if req and reserve: raise ValueError('Borrower already has a ready reservation.')
        ready=bool(req and req['status']=='Ready')
        with self._mutation('RESERVE' if reserve else 'BORROW',item_id):
            self._invalidate(item_id)
            if reserve or (not ready and item['available']==0):
                status='Ready' if item['available']>0 else 'Queued'
                self.db.execute('INSERT INTO waitlist(item_id,user_id,purpose,due,status,created) VALUES(?,?,?,?,?,?)',(item_id,user_id,purpose,due,status,now()))
                if status=='Ready': self.db.execute('UPDATE items SET available=available-1 WHERE id=?',(item_id,))
                return status+' reservation'
            if ready: self.db.execute("UPDATE waitlist SET status='Claimed' WHERE id=?",(req['id'],))
            else: self.db.execute('UPDATE items SET available=available-1 WHERE id=?',(item_id,))
            self.db.execute('INSERT INTO loans(item_id,item_name,user_id,borrower,role,purpose,due,borrowed) VALUES(?,?,?,?,?,?,?,?)',(item_id,item['name'],user_id,borrower['name'],borrower['role'],purpose,due,now()))
        return 'Borrowed successfully'
    def active(self) -> list:
        """List active loans visible to current user via linked list; O(l)."""
        self._signed(); return [r for r in self.loans.traverse() if self.user['role']=='Admin' or r['user_id']==self.user['id']]
    def return_loan(self,loan_id: int,condition: str) -> str:
        """Return and promote FIFO head if serviceable; rebuild O(n log n+l+w)."""
        self._signed(); loan=next((r for r in self.active() if r['id']==loan_id),None)
        if not loan or condition not in ('Good','Damaged','Lost'): raise ValueError('Invalid loan or return condition.')
        item=self.ids.get(loan['item_id']); iid=item['id']; promoted=None; free=item['available']; total=item['quantity']
        with self._mutation('RETURN',iid):
            self.db.execute('UPDATE loans SET returned=?,return_condition=? WHERE id=?',(now(),condition,loan_id))
            if condition=='Good':
                q=self.queues.get(iid)
                if q and not q.is_empty():
                    request=q.dequeue(); promoted=request['id']; self.db.execute("UPDATE waitlist SET status='Ready' WHERE id=?",(promoted,))
                else: free+=1
            elif condition=='Lost': total-=1
            self.db.execute('UPDATE items SET available=?,quantity=?,condition=? WHERE id=?',(free,total,'Damaged' if condition=='Damaged' else item['condition'],iid))
            self.db.execute('DELETE FROM undo'); self.db.execute('INSERT INTO undo VALUES(1,?,?,?,?,?,?)',(loan_id,iid,item['available'],item['quantity'],item['condition'],promoted))
        return 'Returned; next reservation is ready.' if promoted else 'Return recorded.'
    def undo_return(self) -> None:
        """Reverse most recent eligible return; stack peek/pop O(1), rebuild dominates."""
        self._signed()
        try: u=self.undo_stack.peek()
        except IndexError: raise ValueError('No eligible return to undo.')
        loan=self.db.execute('SELECT * FROM loans WHERE id=?',(u['loan_id'],)).fetchone()
        if self.user['role']!='Admin' and loan['user_id']!=self.user['id']: raise PermissionError('You can undo only your own return.')
        with self._mutation('UNDO_RETURN',u['item_id']):
            self.undo_stack.pop(); self.db.execute('UPDATE loans SET returned=NULL,return_condition=NULL WHERE id=?',(u['loan_id'],)); self.db.execute('UPDATE items SET available=?,quantity=?,condition=? WHERE id=?',(u['old_available'],u['old_quantity'],u['old_condition'],u['item_id']))
            if u['promoted']: self.db.execute("UPDATE waitlist SET status='Queued' WHERE id=?",(u['promoted'],))
            self.db.execute('DELETE FROM undo')
    def waitlist(self) -> list:
        """Read visible pending/ready requests; O(w)."""
        self._signed(); rows=self.db.execute("SELECT w.*,i.name item_name,u.name borrower FROM waitlist w JOIN items i ON w.item_id=i.id JOIN users u ON w.user_id=u.id WHERE w.status!='Claimed' ORDER BY w.id")
        return [dict(r) for r in rows if self.user['role']=='Admin' or r['user_id']==self.user['id']]
    def overdue(self) -> list:
        """Heapify active loans and extract earliest overdue first; O(l + o log l)."""
        rows=self.active(); byid=HashTable(); heap=MinHeap(); values=[]
        for r in rows: byid.insert(str(r['id']),r); values.append((r['due'],r['id']))
        heap.heapify(values); out=[]
        while heap.data and heap.peek()[0]<date.today().isoformat(): out.append(byid.get(str(heap.extract_min()[1])))
        return out
    def export(self,kind: str,path: str) -> None:
        """Stable merge-sort export; O(n log n) or O(history log history)."""
        self._admin()
        if kind=='inventory': rows=merge_sort(self.tree.in_order_traversal(),key=lambda r:r['category'].casefold()); fields=['id','name','category','manufacturer','model','serial','quantity','available','condition','location','acquired','image']
        elif kind=='history': rows=merge_sort([dict(r) for r in self.db.execute('SELECT * FROM loans')],key=lambda r:(r['borrowed'],r['id'])); fields=['id','item_id','item_name','user_id','borrower','role','purpose','due','borrowed','returned','return_condition']
        else: raise ValueError('Unknown report type.')
        with open(path,'w',newline='',encoding='utf-8-sig') as f:
            writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader()
            for row in rows:
                writer.writerow({k: ("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v) for k,v in row.items()})
    def backup(self,path: str) -> None:
        """SQLite consistent snapshot plus images/thumbnails; O(database and image bytes)."""
        self._admin()
        with tempfile.TemporaryDirectory() as tmp:
            dbfile=Path(tmp)/'inventory.db'; dest=sqlite3.connect(dbfile)
            try: self.db.backup(dest)
            finally: dest.close()
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
                z.write(dbfile,'inventory.db')
                for folder in ('images','thumbnails'):
                    for p in (self.root/folder).iterdir():
                        if p.is_file(): z.write(p,f'{folder}/{p.name}')
        self.log.info('BACKUP actor=%s',self.user['id'])
    def restore(self,path: str) -> None:
        """Validate archive and replace database/files with rollback on errors; O(archive bytes+n log n)."""
        self._admin(); actor=self.user['id']
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            stage=Path(temp)/'new'; old=Path(temp)/'old'; stage.mkdir(); old.mkdir()
            for folder in ('images','thumbnails'): (stage/folder).mkdir()
            with zipfile.ZipFile(path) as z:
                names=z.namelist()
                if 'inventory.db' not in names or len(names)!=len(set(names)) or sum(i.file_size for i in z.infolist())>2*1024**3: raise ValueError('Invalid or oversized backup.')
                for info in z.infolist():
                    parts=info.filename.split('/')
                    if not (parts==['inventory.db'] or len(parts)==2 and parts[0] in ('images','thumbnails') and parts[1] not in ('','.','..') and '\\' not in parts[1] and ':' not in parts[1]): raise ValueError('Unsafe backup filename.')
                    with z.open(info) as src,open(stage.joinpath(*parts),'wb') as dst: shutil.copyfileobj(src,dst)
            check=sqlite3.connect(stage/'inventory.db')
            try:
                if check.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or check.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('Backup database failed integrity check.')
                for table in ('items','users','loans','waitlist','undo','settings'): check.execute('SELECT * FROM '+table+' LIMIT 1').fetchall()
                for (name,) in check.execute("SELECT image FROM items WHERE image!=''"):
                    if Path(name).name!=name or '\\' in name or not all((stage/folder/name).is_file() for folder in ('images','thumbnails')): raise ValueError('Backup is missing an item image or contains an invalid filename.')
            finally: check.close()
            self.db.close(); moved=[]; installed=[]
            try:
                for name in ('inventory.db','images','thumbnails'):
                    (self.root/name).rename(old/name); moved.append(name); (stage/name).rename(self.root/name); installed.append(name)
                self.db=connect(self.root/'inventory.db'); self.rebuild()
            except Exception:
                try: self.db.close()
                except Exception: pass
                for name in installed:
                    p=self.root/name
                    if p.is_dir(): shutil.rmtree(p)
                    else: p.unlink(missing_ok=True)
                for name in moved: (old/name).rename(self.root/name)
                self.db=connect(self.root/'inventory.db'); self.rebuild(); raise
        self.user=None; self.log.info('RESTORE actor=%s',actor)
