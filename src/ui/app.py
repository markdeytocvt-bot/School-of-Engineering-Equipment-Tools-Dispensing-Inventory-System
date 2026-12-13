"""Tkinter user interface: offline inventory, account management and loan workflow."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date,timedelta
from PIL import Image,ImageTk
from services.inventory import Inventory
from models.item import CONDITIONS

class Form(tk.Toplevel):
    def __init__(self,parent,title,fields,submit):
        super().__init__(parent); self.title(title); self.transient(parent); self.grab_set(); self.resizable(False,False); self.vars={}
        body=ttk.Frame(self,padding=20); body.pack(fill='both',expand=True)
        for i,(key,label,default,choices) in enumerate(fields):
            ttk.Label(body,text=label).grid(row=i,column=0,sticky='w',pady=5,padx=(0,12)); v=tk.StringVar(value=default); self.vars[key]=v
            if choices=='file':
                ttk.Entry(body,textvariable=v,width=32).grid(row=i,column=1,sticky='ew'); ttk.Button(body,text='Browse…',command=lambda v=v:v.set(filedialog.askopenfilename(parent=self,filetypes=[('Photographs','*.jpg *.jpeg *.png')]) or v.get())).grid(row=i,column=2,padx=4)
            elif choices: ttk.Combobox(body,textvariable=v,values=choices,state='readonly',width=30).grid(row=i,column=1,sticky='ew')
            else: ttk.Entry(body,textvariable=v,width=33,show='*' if key=='password' else '').grid(row=i,column=1,sticky='ew')
        def save():
            try:
                result=submit({k:v.get() for k,v in self.vars.items()})
            except Exception as exc: messagebox.showerror('Unable to continue',str(exc),parent=self); return
            if self.winfo_exists(): self.destroy()
            if isinstance(result,str): messagebox.showinfo('EngInventory',result,parent=parent)
        ttk.Button(body,text='Save / Confirm',command=save).grid(row=len(fields),column=1,sticky='e',pady=(14,0)); ttk.Button(body,text='Cancel',command=self.destroy).grid(row=len(fields),column=0,sticky='w',pady=(14,0))
        self.bind('<Escape>',lambda e:self.destroy()); self.focus_set()

class App:
    PAGE=50
    def __init__(self,root: tk.Tk,service: Inventory):
        self.root=root; self.s=service; self.pending=None; self.page=0; self.results=[]; self.photos=[]
        root.title('EngInventory | School of Engineering'); root.geometry('1140x760'); root.minsize(900,620)
        style=ttk.Style(root); style.theme_use('clam'); style.configure('.',font=('Segoe UI',10)); style.configure('TButton',padding=7); style.configure('Treeview',rowheight=50); style.configure('Treeview.Heading',font=('Segoe UI',10,'bold')); style.configure('Accent.TButton',background='#165a72',foreground='white'); style.map('Accent.TButton',background=[('active','#207b92')]); style.configure('Header.TLabel',font=('Segoe UI',21,'bold'),foreground='#12455b'); style.configure('Sub.TLabel',foreground='#526575'); style.configure('TLabelframe.Label',font=('Segoe UI',11,'bold'))
        self.login_screen()
    def clear(self):
        if self.pending is not None: self.root.after_cancel(self.pending); self.pending=None
        self.root.unbind('<Control-z>'); self.root.config(menu=tk.Menu(self.root))
        for widget in self.root.winfo_children(): widget.destroy()
    def login_screen(self) -> None:
        """Display sign-in or first-run administrator setup; O(1)."""
        self.clear(); self.s.user=None
        panel=ttk.Frame(self.root,padding=40); panel.place(relx=.5,rely=.45,anchor='center')
        ttk.Label(panel,text='EngInventory',style='Header.TLabel').pack(anchor='w'); ttk.Label(panel,text='School of Engineering  •  Equipment & Tools',style='Sub.TLabel').pack(anchor='w',pady=(0,22))
        if self.s.first_run():
            ttk.Label(panel,text='First launch: create the administrator account.').pack(anchor='w',pady=8)
            def create(f):
                self.s.create_user(f['id'],f['name'],'Admin',f['password']); self.login_screen(); return 'Administrator created. Sign in now.'
            ttk.Button(panel,text='Create administrator',style='Accent.TButton',command=lambda:Form(self.root,'Administrator setup',[('id','ID number','admin',None),('name','Full name','',None),('password','Password (8+ characters)','',None)],create)).pack(fill='x'); return
        uid=tk.StringVar(); pw=tk.StringVar()
        for title,v,mask in [('ID number',uid,''),('Password',pw,'*')]:
            ttk.Label(panel,text=title).pack(anchor='w'); entry=ttk.Entry(panel,textvariable=v,show=mask,width=38); entry.pack(fill='x',pady=(3,12))
        def login():
            if self.s.login(uid.get(),pw.get()): self.dashboard(); self.launch_alert()
            else: messagebox.showerror('Sign in','Incorrect ID or password.')
        ttk.Button(panel,text='Sign in',style='Accent.TButton',command=login).pack(fill='x'); entry.bind('<Return>',lambda e:login()); entry.focus_set()
    def safe(self,fn):
        try: return fn()
        except Exception as exc: messagebox.showerror('EngInventory',str(exc),parent=self.root); return None
    def dashboard(self) -> None:
        """Create main workspace; page rendering is bounded by PAGE."""
        self.clear(); admin=self.s.user['role']=='Admin'; self.admin=admin
        top=ttk.Frame(self.root,padding=(18,12)); top.pack(fill='x'); ttk.Label(top,text='EngInventory',style='Header.TLabel').pack(side='left'); ttk.Label(top,text=f"{self.s.user['name']}  |  {self.s.user['role']}",style='Sub.TLabel').pack(side='right',padx=10); ttk.Button(top,text='Sign out',command=self.login_screen).pack(side='right')
        bar=ttk.Frame(self.root,padding=(18,0,18,8)); bar.pack(fill='x')
        actions=[('Borrow',lambda:self.borrow(False)),('Reserve',lambda:self.borrow(True)),('Return',self.return_dialog),('Undo return',self.undo),('Overdue',self.show_overdue),('Waitlist',self.show_waitlist)]
        if admin: actions.insert(0,('Add item',self.add)); actions.append(('Accounts',self.accounts))
        for label,cmd in actions: ttk.Button(bar,text=label,command=lambda cmd=cmd:self.safe(cmd),style='Accent.TButton' if label=='Add item' else 'TButton').pack(side='left',padx=(0,5))
        menu=tk.Menu(self.root); self.root.config(menu=menu)
        if admin:
            file=tk.Menu(menu,tearoff=False); menu.add_cascade(label='File',menu=file)
            for label,fn in [('Export inventory CSV',lambda:self.export('inventory')),('Export history CSV',lambda:self.export('history')),('Backup database and photos',self.backup),('Restore backup',self.restore),('Manage accounts',self.accounts)]: file.add_command(label=label,command=lambda fn=fn:self.safe(fn))
        menu.add_command(label='Sign out',command=self.login_screen); self.root.bind('<Control-z>',lambda e:self.safe(self.undo))
        self.tabs=ttk.Notebook(self.root); self.tabs.pack(fill='both',expand=True,padx=18,pady=(0,12)); self.inventory=ttk.Frame(self.tabs,padding=10); self.loans=ttk.Frame(self.tabs,padding=10); self.wait=ttk.Frame(self.tabs,padding=10); self.tabs.add(self.inventory,text='Inventory'); self.tabs.add(self.loans,text='Active loans'); self.tabs.add(self.wait,text='Reservations / notifications')
        search=ttk.Frame(self.inventory); search.pack(fill='x',pady=(0,8)); self.query=tk.StringVar(); self.category=tk.StringVar(value='All categories'); self.order=tk.StringVar(value='A–Z')
        ttk.Label(search,text='Search name, ID or serial').pack(side='left'); ttk.Entry(search,textvariable=self.query,width=30).pack(side='left',padx=8); self.catbox=ttk.Combobox(search,textvariable=self.category,state='readonly',width=20); self.catbox.pack(side='left',padx=4); ttk.Combobox(search,textvariable=self.order,values=('A–Z','Category'),state='readonly',width=12).pack(side='left',padx=4)
        footer=ttk.Frame(self.inventory); footer.pack(fill='x',pady=(0,8)); ttk.Button(footer,text='Details',command=lambda:self.safe(self.details)).pack(side='left');
        if admin:
            ttk.Button(footer,text='Replace photo',command=lambda:self.safe(self.replace)).pack(side='left',padx=4); ttk.Button(footer,text='Delete item',command=lambda:self.safe(self.delete)).pack(side='left',padx=4)
        ttk.Button(footer,text='Next ›',command=lambda:self.turn(1)).pack(side='right'); ttk.Button(footer,text='‹ Previous',command=lambda:self.turn(-1)).pack(side='right',padx=4); self.count=ttk.Label(footer,text=''); self.count.pack(side='right',padx=8)
        self.grid=self.make_tree(self.inventory,[('name','Equipment',220),('id','Item ID',150),('category','Category',120),('available','Free / total',90),('condition','Condition',90),('location','Storage location',180)],image=True); self.grid.bind('<Double-1>',lambda e:self.safe(self.details)); self.grid.bind('<<TreeviewSelect>>',lambda e:None)
        self.loan_grid=self.make_tree(self.loans,[('id','Loan ID',75),('item_name','Equipment',220),('borrower','Borrower',150),('role','Role',90),('due','Due date',110),('purpose','Purpose',240)])
        self.wait_grid=self.make_tree(self.wait,[('id','Request ID',90),('item_name','Equipment',210),('borrower','Borrower',150),('status','Status',110),('due','Due date',110),('created','Requested',175)])
        ttk.Label(self.wait,text='Ready = equipment held for the borrower. Claim it using Borrow on the inventory tab.',style='Sub.TLabel').pack(anchor='w',pady=8)
        for v in (self.query,self.category,self.order): v.trace_add('write',self.schedule)
        self.refresh()
    def make_tree(self,parent,columns,image=False):
        holder=ttk.Frame(parent); holder.pack(fill='both',expand=True); keys=[c[0] for c in columns]; tree=ttk.Treeview(holder,columns=keys,show='tree headings' if image else 'headings',selectmode='browse'); scroll=ttk.Scrollbar(holder,orient='vertical',command=tree.yview); xscroll=ttk.Scrollbar(holder,orient='horizontal',command=tree.xview); tree.configure(yscrollcommand=scroll.set,xscrollcommand=xscroll.set); tree.grid(row=0,column=0,sticky='nsew'); scroll.grid(row=0,column=1,sticky='ns'); xscroll.grid(row=1,column=0,sticky='ew'); holder.rowconfigure(0,weight=1); holder.columnconfigure(0,weight=1)
        if image: tree.heading('#0',text='Photo'); tree.column('#0',width=90,minwidth=90,stretch=False)
        for k,label,w in columns: tree.heading(k,text=label); tree.column(k,width=w,minwidth=60)
        return tree
    def schedule(self,*_):
        if self.pending is not None: self.root.after_cancel(self.pending)
        self.pending=self.root.after(40,self.run_search)
    def run_search(self):
        if self.pending is not None:
            self.root.after_cancel(self.pending)
        self.pending=None; self.page=0; self.results=self.s.search(self.query.get(),'' if self.category.get()=='All categories' else self.category.get(),self.order.get()=='Category'); self.render_page()
    def render_page(self):
        self.grid.delete(*self.grid.get_children()); self.photos=[]; start=self.page*self.PAGE
        for item in self.results[start:start+self.PAGE]:
            photo=''; path=self.s.root/'thumbnails'/item['image']
            if item['image'] and path.is_file():
                try:
                    with Image.open(path) as im: im.thumbnail((70,44)); photo=ImageTk.PhotoImage(im.copy()); self.photos.append(photo)
                except Exception: self.s.log.exception('Thumbnail load failed')
            self.grid.insert('','end',iid=item['id'],text='' if photo else 'No photo',image=photo,values=(item['name'],item['id'],item['category'],f"{item['available']} / {item['quantity']}",item['condition'],item['location']))
        self.count.config(text=f'{start+1 if self.results else 0}–{min(start+self.PAGE,len(self.results))} of {len(self.results)}')
    def turn(self,delta):
        new=self.page+delta
        if 0<=new and new*self.PAGE<len(self.results): self.page=new; self.render_page()
    def refresh(self):
        cats=['All categories']+self.s.categories; self.catbox.configure(values=cats)
        if self.category.get() not in cats: self.category.set('All categories')
        self.run_search(); self.loan_grid.delete(*self.loan_grid.get_children()); self.wait_grid.delete(*self.wait_grid.get_children())
        for r in self.s.active(): self.loan_grid.insert('','end',iid=str(r['id']),values=tuple(r[k] for k in ('id','item_name','borrower','role','due','purpose')))
        for r in self.s.waitlist(): self.wait_grid.insert('','end',iid=str(r['id']),values=tuple(r[k] for k in ('id','item_name','borrower','status','due','created')),tags=(r['status'],))
        self.wait_grid.tag_configure('Ready',background='#d8eee2')
    def selected(self):
        sel=self.grid.selection()
        if not sel: raise ValueError('Select an equipment item in Inventory first.')
        return self.s.ids.get(sel[0])
    def details(self):
        item=self.selected(); win=tk.Toplevel(self.root); win.title(item['name']); body=ttk.Frame(win,padding=20); body.pack(); ttk.Label(body,text=item['name'],style='Header.TLabel').pack(anchor='w')
        if item['image']:
            with Image.open(self.s.root/'images'/item['image']) as im: im.thumbnail((440,300)); win.photo=ImageTk.PhotoImage(im.copy())
            ttk.Label(body,image=win.photo).pack(pady=10)
        else: ttk.Label(body,text='Sample record — actual photo not yet supplied.').pack(pady=10)
        for k in ('id','category','manufacturer','model','serial','quantity','available','condition','location','acquired'): ttk.Label(body,text=f'{k.replace("_"," ").title()}: {item[k]}').pack(anchor='w',pady=2)
    def add(self):
        fields=[('name','Equipment name','',None),('category','Category','',None),('manufacturer','Manufacturer','',None),('model','Model','',None),('serial','Serial number','',None),('quantity','Quantity','1',None),('condition','Condition','Good',CONDITIONS),('location','Storage location','',None),('acquired','Date acquired (YYYY-MM-DD)',date.today().isoformat(),None),('image','Actual photo (≤ 2 MB)','','file')]
        def save(f): iid=self.s.add_item(f,f['image']); self.refresh(); return f'Item added: {iid}'
        Form(self.root,'Add equipment',fields,save)
    def replace(self):
        item=self.selected(); path=filedialog.askopenfilename(filetypes=[('Photographs','*.jpg *.jpeg *.png')]);
        if path: self.s.replace_image(item['id'],path); self.refresh()
    def delete(self):
        item=self.selected()
        if messagebox.askyesno('Delete equipment',f"Permanently delete {item['name']} and its photo?"): self.s.delete_item(item['id']); self.refresh()
    def accounts(self) -> None:
        """Display registered accounts and create new ones; O(u log u) listing."""
        self.s._admin()
        win=tk.Toplevel(self.root); win.title('Account Management'); win.geometry('740x450'); win.minsize(580,340); win.transient(self.root)
        body=ttk.Frame(win,padding=16); body.pack(fill='both',expand=True)
        ttk.Label(body,text='Account Management',style='Header.TLabel').pack(anchor='w')
        ttk.Label(body,text='Registered administrators, students and faculty',style='Sub.TLabel').pack(anchor='w',pady=(0,12))
        footer=ttk.Frame(body); footer.pack(fill='x',pady=(0,10))
        count=ttk.Label(body); count.pack(anchor='w',pady=(0,6))
        tree=self.make_tree(body,[('id','ID number',170),('name','Full name',290),('role','Role',120)])
        def refresh() -> None:
            """Reload public account fields only; O(u log u)."""
            self.s._admin()
            rows=self.s.db.execute('SELECT id,name,role FROM users ORDER BY name COLLATE NOCASE,id').fetchall()
            tree.delete(*tree.get_children())
            for row in rows: tree.insert('','end',values=(row['id'],row['name'],row['role']))
            count.configure(text=f'Total registered users: {len(rows)}')
        def create() -> None:
            """Open account creation and restore the parent modal afterward."""
            def save(f: dict) -> str:
                self.s.create_user(f['id'],f['name'],f['role'],f['password']); refresh(); return 'Account created.'
            dialog=Form(win,'Create account',[('id','ID number','',None),('name','Full name','',None),('role','Role','Student',('Student','Faculty','Admin')),('password','Password (8+ characters)','',None)],save)
            try: win.wait_window(dialog)
            finally:
                if win.winfo_exists(): win.grab_set(); win.focus_set()
        ttk.Button(footer,text='Create Account',style='Accent.TButton',command=create).pack(side='left')
        ttk.Button(footer,text='Refresh',command=refresh).pack(side='left',padx=6)
        ttk.Button(footer,text='Close',command=win.destroy).pack(side='left')
        refresh(); win.bind('<Escape>',lambda e:win.destroy()); win.grab_set(); win.focus_set()
    def borrow(self,reserve):
        item=self.selected(); fields=[('id','Borrower ID number','',None)] if self.admin else []
        fields += [('purpose','Purpose','',None),('due','Due date (YYYY-MM-DD)',(date.today()+timedelta(days=7)).isoformat(),None)]
        def save(f):
            uid=f.get('id',self.s.user['id']); borrower=self.s.get_user(uid)
            if not messagebox.askyesno('Confirm request',f"{borrower['name']} ({borrower['role']})\n{item['name']}\nProceed?",parent=self.root): raise ValueError('Request cancelled.')
            result=self.s.borrow(item['id'],uid,f['purpose'],f['due'],reserve); self.refresh(); return result
        Form(self.root,('Reserve ' if reserve else 'Borrow ')+item['name'],fields,save)
    def return_dialog(self):
        self.tabs.select(self.loans); rows=self.s.active()
        if not rows: raise ValueError('No active loans.')
        choices=[f"{r['id']} | {r['item_name']} | {r['borrower']}" for r in rows]; sel=self.loan_grid.selection(); default=next((v for v in choices if sel and v.split(' | ')[0]==sel[0]),choices[0])
        def save(f): result=self.s.return_loan(int(f['loan'].split(' | ')[0]),f['condition']); self.refresh(); return result
        Form(self.root,'Return equipment',[('loan','Active loan',default,choices),('condition','Return condition','Good',('Good','Damaged','Lost'))],save)
    def undo(self):
        if messagebox.askyesno('Undo last return','Reverse the most recent eligible return?'): self.s.undo_return(); self.refresh(); messagebox.showinfo('Undo','Return reversed.')
    def show_waitlist(self): self.refresh(); self.tabs.select(self.wait)
    def show_overdue(self):
        rows=self.s.overdue(); win=tk.Toplevel(self.root); win.title('Overdue loans — earliest due first'); win.geometry('800x420'); ttk.Label(win,text=f'{len(rows)} overdue loan(s)',style='Header.TLabel').pack(anchor='w',padx=12,pady=10); tree=self.make_tree(win,[('id','Loan',70),('item_name','Equipment',220),('borrower','Borrower',150),('due','Due date',110)])
        for r in rows: tree.insert('','end',values=tuple(r[k] for k in ('id','item_name','borrower','due')))
    def launch_alert(self):
        overdue=self.s.overdue(); ready=[r for r in self.s.waitlist() if r['status']=='Ready'];
        if overdue: self.show_overdue()
        if ready: messagebox.showinfo('Reservations ready',f'{len(ready)} ready reservation(s). Open Waitlist to view.')
    def export(self,kind):
        p=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')],initialfile=kind+'.csv');
        if p: self.s.export(kind,p); messagebox.showinfo('Export','CSV saved.')
    def backup(self):
        p=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('ZIP backup','*.zip')],initialdir=self.s.root/'backups',initialfile=f'inventory-{date.today()}.zip');
        if p: self.s.backup(p); messagebox.showinfo('Backup','Backup saved.')
    def restore(self):
        p=filedialog.askopenfilename(filetypes=[('ZIP backup','*.zip')]);
        if p and messagebox.askyesno('Restore backup','Replace the current database and photos? All later changes will be lost.'): self.s.restore(p); self.login_screen(); messagebox.showinfo('Restore','Backup restored. Sign in again.')
