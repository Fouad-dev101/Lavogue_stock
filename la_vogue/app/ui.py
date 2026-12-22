import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import uuid, logging, sqlite3
from datetime import date
from .core import Store, fmt, BASE
from .reports import generate

class App:
    def __init__(self,root):
        self.root=root; self.s=Store(); self.uid=None; self.lang=self.s.setting('language','fr'); self.page='Dashboard'
        root.title('LA VOGUE — Stock Manager'); root.geometry('1150x740'); root.minsize(850,560)
        style=ttk.Style(); style.theme_use('clam'); style.configure('Treeview',rowheight=30,font=('Segoe UI',10)); style.configure('Treeview.Heading',font=('Segoe UI',10,'bold')); style.configure('TButton',padding=7); style.configure('Title.TLabel',font=('Segoe UI',22,'bold')); style.configure('TFrame',background='#f4f6fa'); style.configure('TLabel',background='#f4f6fa',font=('Segoe UI',10)); root.configure(bg='#f4f6fa')
        root.protocol('WM_DELETE_WINDOW',self.close); self.login()
    def tr(self,fr,en): return fr if self.lang=='fr' else en
    def clear(self):
        for w in self.root.winfo_children(): w.destroy()
    def close(self): self.s.db.close(); self.root.destroy()
    def safe(self,fn):
        try: return fn()
        except Exception as e:
            logging.exception('Operation failed'); code=str(e)
            messages={'quantity':('Quantité invalide (0 à 1 milliard, 3 décimales maximum).','Invalid quantity (0 to 1 billion, up to 3 decimals).'),'insufficient':('Stock insuffisant.','Insufficient stock.'),'permission':('Accès refusé.','Access denied.'),'duplicate':('Opération déjà enregistrée.','Operation already recorded.'),'limit':('Deux comptes maximum.','Maximum two accounts.'),'unit_locked':('Unité verrouillée après un mouvement.','Unit locked after a movement.'),'input':('Données invalides. Mot de passe : 8 caractères minimum.','Invalid input. Password: at least 8 characters.'),'backup':('Sauvegarde invalide.','Invalid backup.')}
            msg=messages.get(code,('Opération impossible. Vérifiez les données et le journal.','Operation failed. Check inputs and log.'))
            messagebox.showerror('LA VOGUE',self.tr(*msg),parent=self.root)
    def login(self):
        self.clear(); first=not self.s.rows('SELECT id FROM users LIMIT 1'); f=ttk.Frame(self.root,padding=35); f.place(relx=.5,rely=.5,anchor='center')
        ttk.Label(f,text='LA VOGUE',style='Title.TLabel').pack(pady=10); ttk.Label(f,text=self.tr('Créer le compte administrateur','Create administrator account') if first else self.tr('Connexion','Sign in')).pack(pady=8)
        name=ttk.Entry(f,width=32); name.pack(pady=5); name.insert(0,'admin' if first else '')
        pw=ttk.Entry(f,show='*',width=32); pw.pack(pady=5)
        def submit():
            if first: self.s.create_user(name.get(),pw.get(),'admin')
            uid=self.s.login(name.get(),pw.get())
            if not uid: raise ValueError('permission')
            self.uid=uid; self.show('Dashboard')
        ttk.Button(f,text=self.tr('Créer et ouvrir','Create and sign in') if first else self.tr('Connexion','Sign in'),command=lambda:self.safe(submit)).pack(pady=10)
        ttk.Button(f,text='Français / English',command=self.toggle_login).pack(); self.root.bind('<Return>',lambda e:self.safe(submit) if self.uid is None else None)
    def toggle_login(self): self.lang='en' if self.lang=='fr' else 'fr'; self.login()
    def label(self,k):
        d={'Dashboard':('Tableau de bord','Dashboard'),'Stock':('Stock','Stock'),'IN':('Entrées','Entries'),'OUT':('Sorties','Exits'),'Categories':('Catégories','Categories'),'Alerts':('Alertes','Alerts'),'History':('Historique','History'),'Reports':('Rapports','Reports'),'Users':('Utilisateurs','Users'),'Settings':('Paramètres','Settings')}
        return self.tr(*d[k])
    def show(self,page):
        self.page=page; self.clear(); side=tk.Frame(self.root,bg='#101e36',width=195); side.pack(side='left',fill='y'); side.pack_propagate(False)
        tk.Label(side,text='LA VOGUE',bg='#101e36',fg='white',font=('Segoe UI',19,'bold')).pack(pady=22)
        admin=self.s.user(self.uid)['role']=='admin'
        for k in ['Dashboard','Stock','IN','OUT','Categories','Alerts','History','Reports','Users','Settings']:
            if k in ('Users','Settings') and not admin: continue
            tk.Button(side,text=self.label(k),anchor='w',bg='#294565' if k==page else '#101e36',fg='white',activebackground='#294565',activeforeground='white',relief='flat',padx=14,pady=7,command=lambda k=k:self.safe(lambda:self.show(k))).pack(fill='x')
        tk.Button(side,text=self.tr('Déconnexion','Sign out'),bg='#101e36',fg='white',relief='flat',command=self.logout).pack(side='bottom',fill='x',pady=12)
        self.main=ttk.Frame(self.root,padding=18); self.main.pack(side='left',fill='both',expand=True); ttk.Label(self.main,text=self.label(page),style='Title.TLabel').pack(anchor='w',pady=(0,12)); self.body=ttk.Frame(self.main); self.body.pack(fill='both',expand=True)
        getattr(self,'page_'+page)()
    def logout(self): self.uid=None; self.login()
    def button(self,parent,text,fn): ttk.Button(parent,text=text,command=lambda:self.safe(fn)).pack(side='left',padx=3,pady=4)
    def bar(self):
        b=ttk.Frame(self.body); b.pack(fill='x',pady=4); return b
    def table(self,cols,rows):
        frame=ttk.Frame(self.body); frame.pack(fill='both',expand=True,pady=6); tree=ttk.Treeview(frame,columns=list(range(len(cols))),show='headings',selectmode='browse');
        for i,c in enumerate(cols):
            tree.heading(i,text=c); tree.column(i,width=115,minwidth=65,command=lambda i=i:self.sort_tree(tree,i,False))
        sb=ttk.Scrollbar(frame,orient='vertical',command=tree.yview); sb.pack(side='right',fill='y'); xb=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview); xb.pack(side='bottom',fill='x'); tree.configure(yscrollcommand=sb.set,xscrollcommand=xb.set); tree.pack(fill='both',expand=True)
        for key,vals in rows: tree.insert('','end',iid=str(key),values=vals)
        return tree
    def sort_tree(self,tree,col,reverse):
        items=sorted(tree.get_children(),key=lambda k:str(tree.set(k,col)).casefold(),reverse=reverse)
        for i,k in enumerate(items): tree.move(k,'',i)
        tree.heading(col,command=lambda:self.sort_tree(tree,col,not reverse))
    def selected(self,t):
        if not t.selection(): raise ValueError('input')
        return int(t.selection()[0])
    def form(self,title,fields,save):
        win=tk.Toplevel(self.root); win.title(title); win.transient(self.root); win.grab_set(); win.resizable(False,False); entries={}
        for i,(key,label,default,options) in enumerate(fields):
            ttk.Label(win,text=label).grid(row=i,column=0,sticky='w',padx=12,pady=5)
            var=tk.StringVar(value=str(default)); entries[key]=var
            if options is not None: w=ttk.Combobox(win,textvariable=var,values=options,state='readonly',width=32)
            else: w=ttk.Entry(win,textvariable=var,width=35,show='*' if key=='password' else '')
            w.grid(row=i,column=1,padx=12,pady=5)
        def submit():
            def run():
                if save({k:v.get() for k,v in entries.items()}) is not False: win.destroy(); self.show(self.page)
            self.safe(run)
        ttk.Button(win,text=self.tr('Valider','Save'),command=submit).grid(row=len(fields),column=1,pady=10,sticky='e',padx=12)
    def field(self,k,fr,en,v='',opts=None): return (k,self.tr(fr,en),v,opts)
    def page_Dashboard(self):
        p=self.s.rows('SELECT * FROM products WHERE active=1'); today=date.today().isoformat(); m=self.s.rows('SELECT kind FROM movements WHERE substr(date,1,10)=?',(today,));
        stats=[(self.tr('Produits','Products'),len(p)),(self.tr('Stock faible','Low stock'),sum(0<r['quantity']<=r['minimum'] for r in p)),(self.tr('Épuisés','Out of stock'),sum(r['quantity']==0 for r in p)),(self.tr('Entrées aujourd’hui','Entries today'),sum(r[0]=='IN' for r in m)),(self.tr('Sorties aujourd’hui','Exits today'),sum(r[0]=='OUT' for r in m))]
        b=self.bar()
        for name,n in stats: ttk.Label(b,text=f'{name}\n{n}',padding=8,relief='ridge').pack(side='left',padx=3)
        self.history_table(limit=15)
    def page_Stock(self):
        b=self.bar(); search=tk.StringVar(); ttk.Entry(b,textvariable=search,width=20).pack(side='left'); cats=self.s.rows('SELECT * FROM categories'); mapping={str(r['id'])+' · '+r['name']:r['id'] for r in cats}; filt=tk.StringVar(value=self.tr('Toutes','All')); ttk.Combobox(b,textvariable=filt,values=[self.tr('Toutes','All')]+list(mapping),state='readonly',width=18).pack(side='left',padx=3)
        if self.s.user(self.uid)['role']=='admin':
            self.button(b,self.tr('Ajouter','Add'),lambda:self.product_form()); self.button(b,self.tr('Modifier','Edit'),lambda:self.product_form(self.selected(self.t)))
        def load(*args):
            for x in self.body.winfo_children():
                if x!=b: x.destroy()
            rows=[]
            for r in self.s.rows('SELECT p.*,c.name AS cat FROM products p JOIN categories c ON c.id=p.category ORDER BY p.name'):
                if search.get().lower() not in r['name'].lower() or (filt.get() in mapping and r['category']!=mapping[filt.get()]): continue
                rows.append((r['id'],[r['name'],r['cat'],fmt(r['quantity']),r['unit'],fmt(r['minimum']),self.status(r),self.tr('Actif','Active') if r['active'] else self.tr('Archivé','Archived')]))
            self.t=self.table([self.tr('Produit','Product'),self.tr('Catégorie','Category'),self.tr('Quantité','Quantity'),self.tr('Unité','Unit'),self.tr('Seuil','Minimum'),self.tr('État','Status'),self.tr('Statut','State')],rows)
        search.trace_add('write',load); filt.trace_add('write',load); load()
    def status(self,r): return self.tr('Épuisé','Out of stock') if r['quantity']==0 else self.tr('Faible','Low') if r['quantity']<=r['minimum'] else self.tr('Normal','Normal')
    def product_form(self,pid=None):
        r=self.s.rows('SELECT * FROM products WHERE id=?',(pid,))[0] if pid else None; cats={str(x['id'])+' · '+x['name']:x['id'] for x in self.s.rows('SELECT * FROM categories WHERE active=1 OR id=?',(r['category'] if r else -1,))};
        if not cats: raise ValueError('input')
        f=self.field; fields=[f('name','Nom','Name',r['name'] if r else ''),f('cat','Catégorie','Category',next((k for k,v in cats.items() if r and v==r['category']),next(iter(cats))),list(cats)),f('unit','Unité','Unit',r['unit'] if r else 'Pièce'),f('min','Seuil minimum','Minimum',fmt(r['minimum']) if r else '0'),f('desc','Description','Description',r['description'] if r else ''),f('supplier','Fournisseur','Supplier',r['supplier'] if r else ''),f('active','Actif','Active',self.tr('Oui','Yes') if not r or r['active'] else self.tr('Non','No'),[self.tr('Oui','Yes'),self.tr('Non','No')])]
        self.form(self.tr('Produit','Product'),fields,lambda d:self.s.product(self.uid,d['name'],cats[d['cat']],d['unit'],d['min'],d['desc'],d['supplier'],pid,int(d['active']==self.tr('Oui','Yes'))))
    def page_IN(self): self.movement_page('IN')
    def page_OUT(self): self.movement_page('OUT')
    def movement_page(self,kind):
        b=self.bar(); self.button(b,self.tr('Nouvelle opération','New movement'),lambda:self.move_form(kind)); self.history_table(kind=kind)
    def move_form(self,kind,rev=None):
        products={str(r['id'])+' · '+r['name']+' ('+fmt(r['quantity'])+' '+r['unit']+')':r for r in self.s.rows('SELECT * FROM products WHERE active=1 ORDER BY name')}
        if not products: raise ValueError('input')
        f=self.field; token=uuid.uuid4().hex; default=next(iter(products)); fields=[f('p','Produit (stock disponible)','Product (available)',default,list(products)),f('amount','Quantité','Quantity'),f('comment','Commentaire / raison','Comment / reason'),f('ref','Référence','Reference'),f('dest','Destination','Destination'),f('supplier','Fournisseur','Supplier')]
        if rev:
            default=next((k for k,v in products.items() if v['id']==rev['product']),None)
            if not default: raise ValueError('input')
            fields[0]=f('p','Produit','Product',default,[default]); fields[1]=f('amount','Quantité','Quantity',fmt(rev['amount']))
        def save(d):
            if not messagebox.askyesno('LA VOGUE',self.tr('Confirmer cette opération ?','Confirm this movement?')): return False
            self.s.move(self.uid,products[d['p']]['id'],kind,d['amount'],token,d['comment'],d['ref'],d['dest'],d['supplier'],rev['id'] if rev else None)
        self.form(self.label(kind),fields,save)
    def page_Alerts(self):
        rows=[(r['id'],[r['name'],fmt(r['quantity']),r['unit'],fmt(r['minimum']),self.status(r)]) for r in self.s.rows('SELECT * FROM products WHERE active=1 AND quantity<=minimum ORDER BY quantity')]; self.table([self.tr('Produit','Product'),self.tr('Quantité','Quantity'),self.tr('Unité','Unit'),self.tr('Seuil','Minimum'),self.tr('État','Status')],rows)
    def page_Categories(self):
        b=self.bar(); f=self.field
        def edit(cid=None):
            r=self.s.rows('SELECT * FROM categories WHERE id=?',(cid,))[0] if cid else None
            yes=self.tr('Oui','Yes'); no=self.tr('Non','No')
            self.form(self.label('Categories'),[f('name','Nom','Name',r['name'] if r else ''),f('desc','Description','Description',r['description'] if r else ''),f('active','Actif','Active',yes if not r or r['active'] else no,[yes,no])],lambda d:self.s.category(self.uid,d['name'],d['desc'],cid,int(d['active']==yes)))
        if self.s.user(self.uid)['role']=='admin':
            self.button(b,self.tr('Ajouter','Add'),edit); self.button(b,self.tr('Modifier','Edit'),lambda:edit(self.selected(t)))
        t=self.table([self.tr('Nom','Name'),self.tr('Description','Description'),self.tr('Actif','Active')],[(r['id'],[r['name'],r['description'],self.tr('Oui','Yes') if r['active'] else self.tr('Non','No')]) for r in self.s.rows('SELECT * FROM categories ORDER BY name')])
    def history_table(self,kind=None,limit=None):
        b=self.bar(); f=self.field; start=tk.StringVar(); end=tk.StringVar(); product=tk.StringVar(); user=tk.StringVar(); category=tk.StringVar(); typ=tk.StringVar()
        if not limit:
            for label,var in [(self.tr('Début AAAA-MM-JJ','From YYYY-MM-DD'),start),(self.tr('Fin','To'),end),(self.tr('Produit','Product'),product),(self.tr('Utilisateur','User'),user)]:
                ttk.Label(b,text=label).pack(side='left'); ttk.Entry(b,textvariable=var,width=12).pack(side='left',padx=2)
        if not limit:
            ttk.Label(b,text=self.tr('Catégorie','Category')).pack(side='left'); ttk.Combobox(b,textvariable=category,values=['']+[r['name'] for r in self.s.rows('SELECT name FROM categories')],state='readonly',width=12).pack(side='left')
            ttk.Label(b,text=self.tr('Type','Type')).pack(side='left'); ttk.Combobox(b,textvariable=typ,values=['','IN','OUT'],state='readonly',width=6).pack(side='left')
        def load():
            nonlocal tree
            if tree: tree.master.destroy()
            sql='SELECT m.*,p.name AS pname,u.name AS uname,c.name AS cat FROM movements m JOIN products p ON p.id=m.product JOIN users u ON u.id=m.user JOIN categories c ON c.id=p.category WHERE 1=1'; args=[]
            for clause,v in [('substr(m.date,1,10)>=?',start.get()),('substr(m.date,1,10)<=?',end.get()),('p.name LIKE ?',('%'+product.get()+'%') if product.get() else ''),('u.name LIKE ?',('%'+user.get()+'%') if user.get() else ''),('m.kind=?',kind),('c.name=?',category.get()),('m.kind=?',typ.get())]:
                if v: sql+=' AND '+clause; args.append(v)
            sql+=' ORDER BY m.id DESC'; sql+=(' LIMIT '+str(int(limit))) if limit else ''
            rows=self.s.rows(sql,args); tree=self.table(['ID',self.tr('Date','Date'),self.tr('Produit','Product'),self.tr('Type','Type'),self.tr('Quantité','Quantity'),self.tr('Avant','Before'),self.tr('Après','After'),self.tr('Utilisateur','User'),self.tr('Commentaire','Comment')],[(r['id'],[r['id'],r['date'],r['pname'],r['kind'],fmt(r['amount'])+' '+r['unit'],fmt(r['previous']),fmt(r['balance']),r['uname'],r['comment']]) for r in rows]); return rows
        tree=None
        if not limit:
            self.button(b,self.tr('Filtrer','Filter'),load)
            if self.s.user(self.uid)['role']=='admin':
                def reverse():
                    r=self.s.rows('SELECT * FROM movements WHERE id=?',(self.selected(tree),))[0]
                    if messagebox.askyesno('LA VOGUE',self.tr('Créer un mouvement inverse ?','Create a reversal?')): self.move_form('OUT' if r['kind']=='IN' else 'IN',r)
                self.button(b,self.tr('Annuler mouvement','Reverse'),reverse)
        load()
    def page_History(self): self.history_table()
    def page_Reports(self):
        b=self.bar(); f=self.field; titles=[self.tr('Rapport journalier','Daily report'),self.tr('Rapport de période','Period report'),self.tr('Inventaire complet','Complete inventory')]
        def setup():
            def save(d):
                from datetime import date
                a=d['start']; z=d['end']; date.fromisoformat(a); date.fromisoformat(z)
                if a>z: raise ValueError('input')
                if d['type']==titles[0]: z=a
                path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.pdf',filetypes=[('PDF','*.pdf')],confirmoverwrite=True)
                if path:
                    generate(self.s,self.uid,path,d['type'],a,z,self.tr); messagebox.showinfo('LA VOGUE',self.tr('Rapport créé.','Report created.'))
            self.form(self.label('Reports'),[f('type','Type','Type',titles[0],titles),f('start','Début AAAA-MM-JJ','Start YYYY-MM-DD',date.today().isoformat()),f('end','Fin AAAA-MM-JJ','End YYYY-MM-DD',date.today().isoformat())],save)
        self.button(b,self.tr('Générer un PDF','Generate PDF'),setup)
    def page_Users(self):
        b=self.bar(); f=self.field; yes=self.tr('Oui','Yes'); no=self.tr('Non','No')
        def add(): self.form(self.label('Users'),[f('name','Identifiant','Username'),f('password','Mot de passe','Password'),f('reports','Rapports autorisés','Reports allowed',no,[yes,no])],lambda d:self.s.create_user(d['name'],d['password'],'employee',self.uid,int(d['reports']==yes)))
        def edit():
            uid=self.selected(t); r=self.s.rows('SELECT * FROM users WHERE id=?',(uid,))[0]
            if uid==self.uid: raise ValueError('input')
            def save(d):
                with self.s.tx():
                    self.s.admin(self.uid); self.s.db.execute('UPDATE users SET active=?,reports=? WHERE id=?',(int(d['active']==yes),int(d['reports']==yes),uid))
                    if d['password']:
                        from .core import hashpw
                        if len(d['password'])<8: raise ValueError('input')
                        self.s.db.execute('UPDATE users SET hash=? WHERE id=?',(hashpw(d['password']),uid))
            self.form(self.label('Users'),[f('active','Actif','Active',yes if r['active'] else no,[yes,no]),f('reports','Rapports autorisés','Reports allowed',yes if r['reports'] else no,[yes,no]),f('password','Nouveau mot de passe (optionnel)','New password (optional)')],save)
        self.button(b,self.tr('Ajouter employé','Add employee'),add); self.button(b,self.tr('Modifier employé','Edit employee'),edit)
        t=self.table([self.tr('Identifiant','Username'),self.tr('Rôle','Role'),self.tr('Actif','Active'),self.tr('Rapports','Reports')],[(r['id'],[r['name'],r['role'],yes if r['active'] else no,yes if r['reports'] else no]) for r in self.s.rows('SELECT * FROM users')])
    def page_Settings(self):
        b=self.bar(); f=self.field
        def language():
            def save(d): self.lang='fr' if d['lang']=='Français' else 'en'; self.s.setsetting(self.uid,'language',self.lang)
            self.form(self.label('Settings'),[f('lang','Langue','Language','Français' if self.lang=='fr' else 'English',['Français','English'])],save)
        def backup():
            p=filedialog.asksaveasfilename(defaultextension='.sqlite3',filetypes=[('SQLite','*.sqlite3')],confirmoverwrite=False)
            if p: self.s.backup(self.uid,p); self.show('Settings')
        def restore():
            p=filedialog.askopenfilename(filetypes=[('SQLite','*.sqlite3'),('All','*.*')]);
            if p and messagebox.askyesno('LA VOGUE',self.tr('Remplacer les données par cette sauvegarde ? Une copie préalable sera conservée.','Replace data with this backup? A pre-restore copy will be kept.')):
                self.s.restore(self.uid,p); self.logout()
        self.button(b,self.tr('Langue','Language'),language); self.button(b,self.tr('Sauvegarder','Backup'),backup); self.button(b,self.tr('Restaurer','Restore'),restore)
        ttk.Label(self.body,text=self.tr('Dernière sauvegarde : ','Last backup: ')+self.s.setting('last_backup',self.tr('Aucune','None'))).pack(anchor='w',pady=12)
