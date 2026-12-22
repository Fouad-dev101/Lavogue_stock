import sqlite3, os, hashlib, hmac, secrets, uuid
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation

BASE = Path(os.environ.get('LOCALAPPDATA', Path.home()/'.local/share'))/'LaVogue'/'StockManager'
SCALE = 1000

def now(): return datetime.now().isoformat(timespec='seconds')
def qty(value):
    try:
        d = Decimal(str(value).replace(',', '.'))
        if not d.is_finite() or d < 0 or d > 1000000000 or d*1000 != (d*1000).to_integral_value(): raise ValueError()
        return int(d*1000)
    except (InvalidOperation, ValueError): raise ValueError('quantity')
def fmt(n): return format(Decimal(n)/1000, 'f').rstrip('0').rstrip('.') if n % 1000 else str(n//1000)
def hashpw(p, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex()
def verify(p, stored):
    return hmac.compare_digest(hashpw(p,stored.split(':')[0]),stored)

class Store:
    def __init__(self, path=None):
        self.path = Path(path or BASE/'stock.sqlite3'); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db = sqlite3.connect(self.path, isolation_level=None); self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON'); self.db.execute('PRAGMA busy_timeout=5000')
        if self.db.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise RuntimeError('Database integrity check failed; preserve the file and restore a backup.')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE NOT NULL, hash TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, reports INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE NOT NULL, description TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE, category INTEGER NOT NULL REFERENCES categories(id), unit TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 0 CHECK(quantity>=0), minimum INTEGER NOT NULL CHECK(minimum>=0), description TEXT NOT NULL DEFAULT '', supplier TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL, modified TEXT NOT NULL, UNIQUE(name,unit));
        CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY, product INTEGER NOT NULL REFERENCES products(id), kind TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0), unit TEXT NOT NULL, previous INTEGER NOT NULL, balance INTEGER NOT NULL CHECK(balance>=0), user INTEGER NOT NULL REFERENCES users(id), date TEXT NOT NULL, comment TEXT NOT NULL DEFAULT '', reference TEXT NOT NULL DEFAULT '', destination TEXT NOT NULL DEFAULT '', supplier TEXT NOT NULL DEFAULT '', token TEXT NOT NULL UNIQUE, reversal INTEGER UNIQUE REFERENCES movements(id));
        CREATE INDEX IF NOT EXISTS movement_date ON movements(date); CREATE INDEX IF NOT EXISTS movement_product ON movements(product);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS schema_version(version INTEGER PRIMARY KEY); INSERT OR IGNORE INTO schema_version VALUES(1);
        ''')
        if not self.db.execute('SELECT 1 FROM categories LIMIT 1').fetchone():
            self.db.executemany('INSERT OR IGNORE INTO categories(name) VALUES(?)',[(x,) for x in ['Alimentation','Boissons','Produits de nettoyage','Fournitures de cuisine','Emballages','Autres']])
    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try: yield; self.db.execute('COMMIT')
        except BaseException: self.db.execute('ROLLBACK'); raise
    def rows(self, sql, args=()): return self.db.execute(sql,args).fetchall()
    def user(self, uid):
        r=self.db.execute('SELECT * FROM users WHERE id=? AND active=1',(uid,)).fetchone()
        if not r: raise ValueError('permission')
        return r
    def admin(self, uid):
        if self.user(uid)['role']!='admin': raise ValueError('permission')
    def create_user(self,name,password,role,actor=None,reports=0):
        if actor is None:
            if self.rows('SELECT id FROM users'): raise ValueError('permission')
            if role!='admin': raise ValueError('permission')
        else: self.admin(actor)
        if not name.strip() or len(password)<8 or role not in ('admin','employee'): raise ValueError('input')
        with self.tx():
            if len(self.rows('SELECT id FROM users'))>=2: raise ValueError('limit')
            self.db.execute('INSERT INTO users(name,hash,role,reports) VALUES(?,?,?,?)',(name.strip(),hashpw(password),role,int(reports)))
    def login(self,name,pw):
        r=self.db.execute('SELECT * FROM users WHERE name=? AND active=1',(name,)).fetchone()
        return r['id'] if r and verify(pw,r['hash']) else None
    def category(self,uid,name,desc='',cid=None,active=1):
        self.admin(uid)
        if not name.strip(): raise ValueError('input')
        if cid: self.db.execute('UPDATE categories SET name=?,description=?,active=? WHERE id=?',(name.strip(),desc,active,cid))
        else: self.db.execute('INSERT INTO categories(name,description) VALUES(?,?)',(name.strip(),desc))
    def product(self,uid,name,category,unit,minimum,desc='',supplier='',pid=None,active=1):
        self.admin(uid); m=qty(minimum)
        if not name.strip() or not unit.strip(): raise ValueError('input')
        with self.tx():
            if pid:
                old=self.rows('SELECT * FROM products WHERE id=?',(pid,))[0]
                if old['unit']!=unit and self.rows('SELECT id FROM movements WHERE product=? LIMIT 1',(pid,)): raise ValueError('unit_locked')
                self.db.execute('UPDATE products SET name=?,category=?,unit=?,minimum=?,description=?,supplier=?,active=?,modified=? WHERE id=?',(name.strip(),category,unit,m,desc,supplier,active,now(),pid))
            else: self.db.execute('INSERT INTO products(name,category,unit,minimum,description,supplier,created,modified) VALUES(?,?,?,?,?,?,?,?)',(name.strip(),category,unit,m,desc,supplier,now(),now()))
    def move(self,uid,pid,kind,amount,token,comment='',reference='',destination='',supplier='',reversal=None):
        self.user(uid); n=qty(amount)
        if n<=0 or kind not in ('IN','OUT'): raise ValueError('quantity')
        with self.tx():
            if self.rows('SELECT id FROM movements WHERE token=?',(token,)): raise ValueError('duplicate')
            p=self.rows('SELECT * FROM products WHERE id=? AND active=1',(pid,))
            if not p: raise ValueError('input')
            p=p[0]; before=p['quantity']; after=before+(n if kind=='IN' else -n)
            if after<0: raise ValueError('insufficient')
            if reversal:
                self.admin(uid)
                r=self.rows('SELECT * FROM movements WHERE id=?',(reversal,))[0]
                if not comment.strip() or r['product']!=pid or r['amount']!=n or r['kind']==kind or r['reversal'] or self.rows('SELECT id FROM movements WHERE reversal=?',(reversal,)): raise ValueError('input')
            self.db.execute('UPDATE products SET quantity=?,modified=? WHERE id=?',(after,now(),pid))
            self.db.execute('INSERT INTO movements(product,kind,amount,unit,previous,balance,user,date,comment,reference,destination,supplier,token,reversal) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(pid,kind,n,p['unit'],before,after,uid,now(),comment,reference,destination,supplier,token,reversal))
    def setting(self,key,default=''):
        r=self.rows('SELECT value FROM settings WHERE key=?',(key,)); return r[0][0] if r else default
    def setsetting(self,uid,key,value):
        self.admin(uid); self.db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(key,value))
    def backup(self,uid,path):
        self.admin(uid); dest=Path(path)
        if dest.resolve()==self.path.resolve(): raise ValueError('input')
        # Exclusive creation: never overwrite an existing backup.
        with dest.open('xb'): pass
        try:
            target=sqlite3.connect(dest)
            try: self.db.backup(target)
            finally: target.close()
            self.setsetting(uid,'last_backup',now())
        except BaseException: dest.unlink(missing_ok=True); raise
    def restore(self,uid,path):
        self.admin(uid); src=Path(path).resolve()
        if src==self.path.resolve(): raise ValueError('input')
        other=sqlite3.connect(src.as_uri()+'?mode=ro',uri=True)
        try:
            if other.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or other.execute('SELECT max(version) FROM schema_version').fetchone()[0]!=1 or other.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('backup')
            for table in ['users','categories','products','movements','settings']: other.execute('SELECT * FROM '+table+' LIMIT 1').fetchall()
            self.backup(uid,self.path.parent/('pre-restore-'+uuid.uuid4().hex+'.sqlite3'))
            other.backup(self.db)
        finally: other.close()
