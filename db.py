import os, sqlite3, hashlib, hmac, datetime as dt
from decimal import Decimal, InvalidOperation
from pathlib import Path

DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "LaVogueStock"

class Err(Exception): pass

def milli(text):
    try:
        v = Decimal(str(text).strip().replace(",", "."))
        if not v.is_finite() or v < 0 or v > 10**9 or v*1000 != int(v*1000): raise Err("bad_qty")
    except InvalidOperation: raise Err("bad_qty")
    return int(v*1000)

def show(n): return f"{Decimal(n)/1000:f}".rstrip("0").rstrip(".") if n % 1000 else str(n//1000)
def _hash(pw, salt): return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200_000)

class Store:
    def __init__(self, path=None):
        path = Path(path or DATA/"stock.db"); path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.c = sqlite3.connect(path, isolation_level=None)
        self.c.executescript("""
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE,pw BLOB,salt BLOB,admin INT);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY,name TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE,
 cat INT REFERENCES categories,unit TEXT,qty INT DEFAULT 0 CHECK(qty>=0),min INT,active INT DEFAULT 1);
CREATE TABLE IF NOT EXISTS moves(id INTEGER PRIMARY KEY,pid INT REFERENCES products,kind TEXT,delta INT,
 before INT,after INT,at TEXT,uid INT REFERENCES users,note TEXT);
CREATE TRIGGER IF NOT EXISTS no_edit BEFORE UPDATE ON moves BEGIN SELECT RAISE(ABORT,'locked'); END;
CREATE TRIGGER IF NOT EXISTS no_del BEFORE DELETE ON moves BEGIN SELECT RAISE(ABORT,'locked'); END;""")
        have = [r[1] for r in self.q("PRAGMA table_info(moves)")]
        for col, kind in (("who","TEXT DEFAULT ''"), ("price","INT DEFAULT 0")):
            if col not in have: self.q(f"ALTER TABLE moves ADD COLUMN {col} {kind}")
        for tab, col, kind in (("moves","payer","TEXT DEFAULT ''"), ("products","sub","TEXT DEFAULT ''"),
                               ("products","per","REAL DEFAULT 1"), ("products","supplier","TEXT DEFAULT ''")):
            if col not in [r[1] for r in self.q(f"PRAGMA table_info({tab})")]: self.q(f"ALTER TABLE {tab} ADD COLUMN {col} {kind}")
        if not self.q("SELECT 1 FROM categories"):
            for n in ("Alimentation / مواد غذائية","Boissons / مشروبات","Nettoyage / تنظيف",
                      "Cuisine / مطبخ","Emballages / تغليف","Autres / أخرى"):
                self.q("INSERT INTO categories(name) VALUES(?)", n)

    def q(self, sql, *a): return self.c.execute(sql, a).fetchall()
    def get(self, k, d): r = self.q("SELECT v FROM settings WHERE k=?", k); return r[0][0] if r else d
    def set(self, k, v): self.q("INSERT OR REPLACE INTO settings VALUES(?,?)", k, v)

    def add_user(self, name, pw):
        n = self.q("SELECT count(*) FROM users")[0][0]
        if n >= 2: raise Err("two_max")
        if not name.strip() or len(pw) < 4: raise Err("bad_user")
        salt = os.urandom(16)
        try: self.q("INSERT INTO users(name,pw,salt,admin) VALUES(?,?,?,?)", name.strip(), _hash(pw,salt), salt, int(n==0))
        except sqlite3.IntegrityError: raise Err("duplicate")

    def login(self, name, pw):
        for uid, h, salt, admin in self.q("SELECT id,pw,salt,admin FROM users WHERE name=?", name.strip()):
            if hmac.compare_digest(h, _hash(pw, salt)): return uid, bool(admin)
        raise Err("bad_login")

    def save_product(self, pid, name, cat, unit, minimum):
        if not name.strip(): raise Err("bad_name")
        a = (name.strip(), cat, unit, milli(minimum))
        try:
            if pid: self.q("UPDATE products SET name=?,cat=?,unit=?,min=? WHERE id=?", *a, pid)
            else: self.q("INSERT INTO products(name,cat,unit,min) VALUES(?,?,?,?)", *a)
        except sqlite3.IntegrityError: raise Err("duplicate")

    def move(self, pid, kind, qty, uid, note="", who="", price="0", payer=""):
        """kind: IN, OUT, or FIX (qty = what was counted on the shelf)."""
        n, cost = milli(qty), float(price)*1000
        if kind != "FIX" and n == 0: raise Err("bad_qty")
        if kind == "FIX" and not note.strip(): raise Err("need_note")
        self.q("BEGIN IMMEDIATE")
        try:
            old = self.q("SELECT qty FROM products WHERE id=? AND active=1", pid)[0][0]
            new = old+n if kind=="IN" else old-n if kind=="OUT" else n
            if new < 0: raise Err("not_enough")
            self.q("UPDATE products SET qty=? WHERE id=?", new, pid)
            self.q("INSERT INTO moves(pid,kind,delta,before,after,at,uid,note,who,price,payer) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                   pid, kind, new-old, old, new, dt.datetime.now().isoformat(" ","seconds"), uid, note.strip(), who.strip(), cost, payer.strip())
            self.q("COMMIT")
        except BaseException:
            self.q("ROLLBACK"); raise

    def products(self, text=""):
        return self.q("""SELECT p.id,p.name,c.name,p.qty,p.unit,p.min,p.cat FROM products p JOIN categories c
            ON c.id=p.cat WHERE p.active=1 AND (p.name LIKE ? OR c.name LIKE ?) ORDER BY p.name""", f"%{text}%", f"%{text}%")

    def history(self, start, end):
        return self.q("""SELECT m.at,p.name,m.kind,m.delta,p.unit,m.before,m.after,u.name,m.note,m.who,m.price FROM moves m
            JOIN products p ON p.id=m.pid JOIN users u ON u.id=m.uid
            WHERE date(m.at) BETWEEN ? AND ? ORDER BY m.id DESC""", start, end)

    def last_price(self, pid):
        r = self.q("SELECT price FROM moves WHERE pid=? AND kind='IN' AND price>0 ORDER BY id DESC LIMIT 1", pid)
        return r[0][0] if r else 0

    def last(self, pid, kind):
        """what was typed last time: (qty, who, unit price)"""
        r = self.q("SELECT abs(delta),who,price FROM moves WHERE pid=? AND kind=? AND note<>'undo' ORDER BY id DESC LIMIT 1", pid, kind)
        return r[0] if r else (1000, "", 0)

    def names(self, kind):
        return [r[0] for r in self.q("SELECT DISTINCT who FROM moves WHERE kind=? AND who<>'' ORDER BY who", kind)]

    def spending(self, since):
        """money per supplier; an undone entry is subtracted"""
        return self.q("""SELECT who, sum(delta*price)/1000000.0 FROM moves WHERE price>0 AND (kind='IN' OR note='undo')
            AND date(at)>=? GROUP BY who HAVING sum(delta*price)<>0 ORDER BY 2 DESC""", since)

    def backup(self, folder):
        dest = Path(folder)/f"lavogue_{dt.datetime.now():%Y%m%d_%H%M%S}.db"
        out = sqlite3.connect(dest); self.c.backup(out); out.close()
        return dest
