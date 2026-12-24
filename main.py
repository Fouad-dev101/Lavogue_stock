import sys, html, logging, sqlite3, datetime as dt
from PySide6.QtCore import Qt
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout, QColor
from PySide6.QtWidgets import *
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from db import Store, Err, DATA, show
from i18n import T, LANGS, UNITS

db = None
def lang(): return db.get("lang","ar")
def t(k): return T[k][("fr","en","ar").index(lang())]
def money(v): return f"{v:.2f} {db.get('currency','DH')}"
def today(days=0): return (dt.date.today()-dt.timedelta(days)).isoformat()

def style():
    size = 20 if db.get("big","0")=="1" else 16
    return f"""QWidget{{background:#faf9f6;color:#1d1d1b;font-family:'Segoe UI';font-size:{size}px}}
QListWidget#side{{background:#151513;color:#e9e4d6;border:0;font-size:{size+2}px}}
QListWidget#side::item{{padding:18px}} QListWidget#side::item:selected{{background:#c9a227;color:#151513}}
QPushButton{{background:white;border:1px solid #d8d4ca;border-radius:6px;padding:10px 16px}}
QPushButton#main{{background:#151513;color:#e3c04a;font-weight:bold;padding:16px}}
QLineEdit,QComboBox,QDoubleSpinBox,QTableWidget{{background:white;border:1px solid #d8d4ca;border-radius:6px;padding:7px}}
QDoubleSpinBox{{min-height:28px}}
QTableWidget{{alternate-background-color:#f4f2ec}} QTableWidget::item:selected{{background:#f1e3ae;color:#111}}
QHeaderView::section{{background:#ece8dc;border:0;padding:10px;font-weight:bold}}"""

def products():
    keys = "id name cat catid unit sub per qty min supplier".split()
    return [dict(zip(keys,r)) for r in db.q("""SELECT p.id,p.name,c.name,p.cat,p.unit,p.sub,p.per,p.qty,p.min,p.supplier
        FROM products p JOIN categories c ON c.id=p.cat WHERE p.active=1 ORDER BY p.name""")]

def amount(p, base):
    """stored quantity (smallest unit, x1000) as readable text"""
    unit = p["unit"]
    if not p["sub"]: return f"{show(base)} {unit}"
    whole, rest = divmod(base, round(p["per"]*1000))
    return f"{whole} {unit}" + (f" + {show(rest)} {p['sub']}" if rest else "")

def state(p): return "out" if p["qty"]==0 else "low" if p["qty"]<=p["min"] else "ok"
def last_in(pid):
    r = db.q("SELECT at,who,price,payer,abs(delta) FROM moves WHERE pid=? AND kind='IN' AND note<>'undo' ORDER BY id DESC LIMIT 1", pid)
    return r[0] if r else ("","",0,"",0)

def spin(v=0):
    w = QDoubleSpinBox(); w.setDecimals(3); w.setMaximum(10**6); w.setValue(v); w.setButtonSymbols(QAbstractSpinBox.NoButtons); return w

class Qty(QWidget):
    """unit box, plus a sub unit box when the product has one"""
    def __init__(self, p, base=0):
        super().__init__(); h = QHBoxLayout(self); h.setContentsMargins(0,0,0,0)
        self.per = p["per"] if p["sub"] else 1
        whole, rest = divmod(base, round(self.per*1000)) if p["sub"] else (base/1000, 0)
        self.a, self.b = spin(whole), spin(rest/1000)
        h.addWidget(self.a); h.addWidget(QLabel(p["unit"]))
        if p["sub"]: h.addWidget(self.b); h.addWidget(QLabel(p["sub"]))
    def base(self): return round((self.a.value()*self.per + self.b.value())*1000)

def combo(items, current="", editable=True):
    w = QComboBox(); w.setEditable(editable); w.addItems(items); w.setCurrentText(current); return w
def used(col): return [r[0] for r in db.q(f"SELECT DISTINCT {col} FROM moves WHERE {col}<>''")]
def units(): return UNITS + db.get("units","").split("\n")[1:]

def btn(layout, text, fn, main=False):
    b = QPushButton(text); b.clicked.connect(lambda: fn())
    if main: b.setObjectName("main")
    layout.addWidget(b); return b

def table(heads, rows):
    w = QTableWidget(len(rows), len(heads)); w.setHorizontalHeaderLabels(heads); w.verticalHeader().hide()
    w.setEditTriggers(QAbstractItemView.NoEditTriggers); w.setSelectionBehavior(QAbstractItemView.SelectRows)
    w.setAlternatingRowColors(True); w.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    for i,r in enumerate(rows):
        for j,v in enumerate(r): w.setItem(i,j,QTableWidgetItem(str(v)))
    return w

def report(key):
    ps = products()
    if key in ("r_stock","r_low"):
        rows, total = [], 0
        for p in ps:
            if key=="r_low" and state(p)=="ok": continue
            at, who, price, payer, _ = last_in(p["id"]); value = p["qty"]*price/1e6; total += value
            rows.append([p["name"], p["cat"], amount(p,p["qty"]), t(state(p)), who or p["supplier"], at[:10], round(value,2), payer])
        return [t(k) for k in ("name","cat","qty","status","supplier","last","amount","payer")], rows, total
    start = {"r_today":today(), "r_buy":today(30), "r_used":today(30), "r_all":"2000-01-01"}[key]
    info = {p["id"]:p for p in ps}
    found = db.q("""SELECT m.at,p.name,m.kind,m.delta,m.after,m.who,m.price,m.payer,p.unit,p.sub,p.per,m.note FROM moves m
        JOIN products p ON p.id=m.pid WHERE date(m.at)>=? ORDER BY m.id DESC""", start)
    rows, total = [], 0
    for at,name,kind,delta,after,who,price,payer,unit,sub,per,note in found:
        if key=="r_buy" and not (kind=="IN" or (note=="undo" and price)): continue
        if key=="r_used" and not (kind=="OUT" or (note=="undo" and not price and delta>0)): continue
        p = {"unit":unit,"sub":sub,"per":per}; value = delta*price/1e6; total += value
        rows.append([at[:16], name, t(kind), ("+" if delta>0 else "-")+amount(p,abs(delta)), amount(p,after), who, round(value,2) if price else "", payer])
    heads = [t(k) for k in ("date","name","type","qty","after")] + [t("supplier")+" / "+t("who"), t("amount"), t("payer")]
    return heads, rows, total

def write_pdf(path, title, heads, rows, total):
    esc = lambda v: html.escape(str(v))
    body = "".join(f"<tr bgcolor='{'#f4f2ec' if i%2 else '#ffffff'}'>"+"".join(f"<td>{esc(v)}</td>" for v in r)+"</tr>" for i,r in enumerate(rows))
    doc = QTextDocument()
    doc.setHtml(f"<div dir='{'rtl' if lang()=='ar' else 'ltr'}'><table width='100%' bgcolor='#151513' cellpadding='14'><tr><td>"
        f"<font color='#e3c04a' size='6'><b>{esc(db.get('shop','LA VOGUE'))}</b></font><br><font color='white' size='4'>{esc(title)}"
        f" | {dt.datetime.now():%d/%m/%Y %H:%M}</font></td></tr></table><br><table width='100%' cellspacing='0' cellpadding='6'>"
        "<tr bgcolor='#e3c04a'>"+"".join(f"<th>{esc(h)}</th>" for h in heads)+f"</tr>{body}</table>"
        f"<h3>{t('total')}: {money(total)} ({len(rows)})</h3></div>")
    w = QPdfWriter(path); w.setPageSize(QPageSize(QPageSize.A4)); w.setPageOrientation(QPageLayout.Landscape); w.setResolution(96); doc.print_(w)

def write_excel(path, title, heads, rows, total):
    book = Workbook(); s = book.active; s.sheet_view.rightToLeft = lang()=="ar"
    s.append([f"{db.get('shop','LA VOGUE')} | {title} | {today()}"]); s.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(heads))
    s.append(heads)
    for r in rows: s.append(r)
    line = Side(style="thin", color="D8D4CA")
    for row in s.iter_rows():
        for c in row:
            if isinstance(c.value,str): c.data_type = "s"
            c.border = Border(top=line,bottom=line,left=line,right=line); c.alignment = Alignment(vertical="center")
            fill = "151513" if c.row==1 else "E3C04A" if c.row==2 else "F4F2EC" if c.row%2==0 else "FFFFFF"
            c.fill = PatternFill("solid", fgColor=fill)
            if c.row<3: c.font = Font(bold=True, size=16 if c.row==1 else 11, color="E3C04A" if c.row==1 else "151513")
    for i in range(len(heads)): s.column_dimensions[chr(65+i)].width = 24
    s.append([t("total"), round(total,2)]); s.cell(s.max_row,1).font = s.cell(s.max_row,2).font = Font(bold=True)
    s.freeze_panes = "A3"; s.auto_filter.ref = f"A2:{chr(64+len(heads))}{len(rows)+2}"
    s.page_setup.orientation = "landscape"; book.save(path)

def dialog(parent, title, fields, save):
    d = QDialog(parent); d.setWindowTitle(title); d.setMinimumWidth(520); f = QFormLayout(d)
    for label,w in fields: f.addRow(label,w)
    bb = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(t("save")); bb.button(QDialogButtonBox.Cancel).setText(t("cancel"))
    def ok():
        try: save(); d.accept()
        except Err as e: QMessageBox.warning(d,"LA VOGUE",t(str(e)))
    bb.accepted.connect(ok); bb.rejected.connect(d.reject); f.addRow(bb); parent.dlg = d
    return d.exec()==QDialog.Accepted

class Main(QMainWindow):
    PAGES = ["stock","ins","outs","hist","reports","settings"]
    def __init__(self):
        super().__init__(); self.resize(1200,750)
        if not db.q("SELECT 1 FROM users"): db.q("INSERT INTO users(name,admin) VALUES('stock',1)")
        self.uid = db.q("SELECT min(id) FROM users")[0][0]; self.go("stock")

    def go(self, page):
        self.page = page; QApplication.instance().setStyleSheet(style())
        QApplication.instance().setLayoutDirection(Qt.RightToLeft if lang()=="ar" else Qt.LeftToRight)
        self.setWindowTitle(db.get("shop","LA VOGUE"))
        root = QWidget(); h = QHBoxLayout(root); h.setContentsMargins(0,0,0,0)
        side = QListWidget(); side.setObjectName("side"); side.setFixedWidth(230); side.addItems([t(k) for k in self.PAGES])
        side.setCurrentRow(self.PAGES.index(page))
        # rebuild after the click has finished, because it destroys this list
        side.currentRowChanged.connect(lambda i: self.go(self.PAGES[i]), Qt.QueuedConnection)
        h.addWidget(side); l = QVBoxLayout(); l.setContentsMargins(16,16,16,16); h.addLayout(l,1)
        self.setCentralWidget(root); getattr(self,page)(l)

    def finder(self, l, heads, row_of):
        search = QLineEdit(); search.setPlaceholderText(t("search")); l.addWidget(search)
        ps = sorted(products(), key=lambda p: (["out","low","ok"].index(state(p)), p["name"].lower()))
        w = table(heads, [row_of(p) for p in ps]); l.addWidget(w,1)
        for i,p in enumerate(ps):
            w.item(i,1).setBackground(QColor({"out":"#f6c1bc","low":"#fbe0b0","ok":"#d9efd9"}[state(p)]))
        search.textChanged.connect(lambda s: [w.setRowHidden(i, s.lower() not in (p["name"]+p["cat"]+p["supplier"]).lower()) for i,p in enumerate(ps)])
        return w, ps

    def stock(self, l):
        top = QHBoxLayout(); l.addLayout(top); ps = products()
        value = sum(p["qty"]*last_in(p["id"])[2] for p in ps)/1e6
        top.addWidget(QLabel(f"{len(ps)} {t('name')}   |   {t('low')}: {sum(state(p)=='low' for p in ps)}   |   {t('out')}: {sum(state(p)=='out' for p in ps)}   |   {money(value)}"),1)
        btn(top, t("new"), self.new, True).setObjectName("main")
        def row(p):
            at, who, price, payer, q = last_in(p["id"])
            return [p["name"], amount(p,p["qty"]), p["cat"], who or p["supplier"], at[:10], money(q*price/1e6) if price else "", payer]
        w, shown = self.finder(l, [t(k) for k in ("name","qty","cat","supplier","last","price","payer")], row)
        w.cellDoubleClicked.connect(lambda r,c: self.edit(shown[r])); l.addWidget(QLabel(t("edit")))

    def ins(self, l): self.move_page(l,"IN")
    def outs(self, l): self.move_page(l,"OUT")

    def move_page(self, l, kind):
        h = QHBoxLayout(); l.addLayout(h); left, right = QVBoxLayout(), QVBoxLayout(); h.addLayout(left,3); h.addLayout(right,2)
        if kind=="IN": btn(left, t("new"), self.new)
        w, ps = self.finder(left, [t("name"), t("qty")], lambda p: [p["name"], amount(p,p["qty"])])
        panel = QWidget(); right.addWidget(panel); right.addStretch(); f = QFormLayout(panel); f.setRowWrapPolicy(QFormLayout.WrapAllRows)
        f.addRow(QLabel(t("pick")))
        def choose():
            rows = w.selectionModel().selectedRows()
            if not rows: return
            while f.rowCount(): f.removeRow(0)
            p = ps[rows[0].row()]; _, who, price, payer, q = last_in(p["id"])
            if kind=="OUT":
                prev = db.q("SELECT abs(delta),who FROM moves WHERE pid=? AND kind='OUT' ORDER BY id DESC LIMIT 1", p["id"])
                q, who = prev[0] if prev else (0,"")
            elif not who: who = p["supplier"]
            qty = Qty(p,q); name = combo(used("who") if kind=="OUT" else sorted(set(used("who")+[who])), who)
            title = QLabel(f"<h2>{html.escape(p['name'])}</h2>{amount(p,p['qty'])}"); f.addRow(title)
            f.addRow(t("supplier" if kind=="IN" else "who"), name); f.addRow(t("qty"), qty)
            left_label = QLabel()
            def preview():
                new = p["qty"] + (qty.base() if kind=="IN" else -qty.base())
                left_label.setText(f"{t('after')}: {amount(p,new)}" if new>=0 else t("not_enough"))
            qty.a.valueChanged.connect(preview); qty.b.valueChanged.connect(preview)
            if kind=="IN":
                paid, by = spin(q*price/1e6), combo(used("payer"), payer)
                paid.setDecimals(2); f.addRow(f"{t('price')} ({db.get('currency','DH')})", paid); f.addRow(t("payer"), by)
                unit = [price/1000]
                def follow(): paid.setValue(qty.base()/1000*unit[0])
                qty.a.valueChanged.connect(follow); qty.b.valueChanged.connect(follow)
                paid.editingFinished.connect(lambda: unit.__setitem__(0, paid.value()*1000/qty.base() if qty.base() else 0))
            f.addRow(left_label); preview()
            def save():
                base = qty.base()
                if not name.currentText().strip(): raise Err("need_who")
                if not base: raise Err("bad_qty")
                unit_price = paid.value()*1000/base if kind=="IN" else 0
                db.move(p["id"], kind, f"{base/1000:.3f}", self.uid, "", name.currentText(), str(unit_price), by.currentText() if kind=="IN" else "")
                self.statusBar().showMessage(f"{t('done')}: {p['name']}", 5000); self.go(self.page)
            b = QPushButton(t("save")); b.setObjectName("main"); b.clicked.connect(lambda: save()); f.addRow(b)
        w.itemSelectionChanged.connect(choose)

    def new(self):
        name, sup, cat = QLineEdit(), combo(used("who")), QComboBox()
        for i,n in db.q("SELECT id,name FROM categories"): cat.addItem(n,i)
        unit, sub, per = combo(units(), UNITS[0], False), combo([""]+units()), spin(1)
        q, price, by, low = spin(), spin(), combo(used("payer")), spin(float(db.get("warn","1"))); price.setDecimals(2)
        def save():
            small = sub.currentText().strip(); n = per.value() if small else 1
            if n<=0 or q.value()<0: raise Err("bad_qty")
            if db.q("SELECT 1 FROM products WHERE name=?", name.text().strip()): raise Err("duplicate")
            db.save_product(None, name.text(), cat.currentData(), unit.currentText(), f"{low.value()*n:.3f}")
            pid = db.q("SELECT id FROM products WHERE name=?", name.text().strip())[0][0]
            db.q("UPDATE products SET sub=?,per=?,supplier=? WHERE id=?", small, n, sup.currentText().strip(), pid)
            base = q.value()*n
            if base: db.move(pid, "IN", f"{base:.3f}", self.uid, "", sup.currentText(), str(price.value()/base), by.currentText())
        fields = [("name",name),("supplier",sup),("cat",cat),("unit",unit),("sub",sub),("per",per),("qty",q),("price",price),("payer",by),("min",low)]
        if dialog(self, t("new"), [(t(k),w) for k,w in fields], save): self.go(self.page)

    def edit(self, p):
        name, cat, gone = QLineEdit(p["name"]), QComboBox(), QCheckBox(t("remove"))
        for i,n in db.q("SELECT id,name FROM categories"): cat.addItem(n,i)
        cat.setCurrentIndex(cat.findData(p["catid"]))
        sup = combo(used("who"), p["supplier"]); q, low = Qty(p,p["qty"]), Qty(p,p["min"])
        def save():
            if db.q("SELECT 1 FROM products WHERE name=? AND id<>?", name.text().strip(), p["id"]): raise Err("duplicate")
            db.save_product(p["id"], name.text(), cat.currentData(), p["unit"], f"{low.base()/1000:.3f}")
            db.q("UPDATE products SET supplier=? WHERE id=?", sup.currentText().strip(), p["id"])
            if q.base()!=p["qty"]: db.move(p["id"], "FIX", f"{q.base()/1000:.3f}", self.uid, "fix")
            if gone.isChecked(): db.q("UPDATE products SET active=0 WHERE id=?", p["id"])
        if dialog(self, p["name"], [(t("name"),name),(t("cat"),cat),(t("supplier"),sup),(t("qty"),q),(t("min"),low),("",gone)], save): self.go(self.page)

    def hist(self, l):
        btn(l, t("undo"), self.undo).setObjectName("undo")
        heads, rows, _ = report("r_all"); l.addWidget(table(heads, rows))

    def undo(self):
        r = db.q("""SELECT m.pid,m.delta,m.note,p.qty,m.who,m.price,m.payer FROM moves m JOIN products p ON p.id=m.pid
                    WHERE p.active=1 ORDER BY m.id DESC LIMIT 1""")
        if not r or r[0][2]=="undo": raise Err("nothing")
        pid,delta,_,qty,who,price,payer = r[0]
        db.move(pid, "FIX", f"{(qty-delta)/1000:.3f}", self.uid, "undo", who, str(price/1000), payer); self.go(self.page)

    def reports(self, l):
        for key in ("r_today","r_stock","r_low","r_buy","r_used","r_all"):
            row = QHBoxLayout(); l.addLayout(row); row.addWidget(QLabel(f"<h3>{t(key)}</h3>"),1)
            for ext in ("pdf","xlsx"):
                btn(row, "PDF" if ext=="pdf" else "Excel", lambda key=key, ext=ext: self.export(key,ext)).setObjectName(key+ext)
        l.addStretch()

    def export(self, key, ext):
        path,_ = QFileDialog.getSaveFileName(self, t(key), f"{key[2:]}_{today()}.{ext}", f"*.{ext}")
        if not path: return
        (write_pdf if ext=="pdf" else write_excel)(path, t(key), *report(key))
        QMessageBox.information(self, "LA VOGUE", f"{t('done')}\n{path}")

    def settings(self, l):
        f = QFormLayout(); l.addLayout(f)
        def keep(key, value): db.set(key, value)
        language = combo(["العربية","Français","English"], editable=False); language.setCurrentIndex(LANGS.index(lang()))
        language.activated.connect(lambda i: (keep("lang",LANGS[i]), self.go("settings")), Qt.QueuedConnection)
        big = QCheckBox(); big.setChecked(db.get("big","0")=="1")
        big.clicked.connect(lambda on: (keep("big","1" if on else "0"), self.go("settings")), Qt.QueuedConnection)
        f.addRow(t("language"), language); f.addRow(t("big"), big)
        for key, default in (("shop","LA VOGUE"),("currency","DH"),("warn","1")):
            w = QLineEdit(db.get(key,default)); f.addRow(t(key), w)
            def done(key=key, w=w):
                v = w.text().strip().replace(",",".")
                if key=="warn":
                    try: float(v)
                    except ValueError: return w.setText(db.get(key,"1"))
                if v: keep(key,v)
            w.editingFinished.connect(done)
        for key, fn in (("addcat",self.add_category),("rencat",self.rename_category),("addunit",self.add_unit),
                        ("usb",self.usb),("backup",self.backup),("restore",self.restore)):
            btn(l, t(key), fn).setObjectName(key)
        l.addWidget(QLabel(db.get("usb",""))); l.addStretch()

    def ask(self, title, value=""):
        text, ok = QInputDialog.getText(self, title, title, text=value); return text.strip() if ok else ""
    def add_category(self):
        n = self.ask(t("addcat"))
        if n: db.q("INSERT OR IGNORE INTO categories(name) VALUES(?)", n)
    def rename_category(self):
        names = [r[0] for r in db.q("SELECT name FROM categories")]
        old, ok = QInputDialog.getItem(self, t("rencat"), t("cat"), names, 0, False)
        new = self.ask(t("rencat"), old) if ok else ""
        if new:
            try: db.q("UPDATE categories SET name=? WHERE name=?", new, old)
            except sqlite3.IntegrityError: raise Err("duplicate")
    def add_unit(self):
        n = self.ask(t("addunit"))
        if n: db.set("units", db.get("units","")+"\n"+n)
    def usb(self):
        folder = QFileDialog.getExistingDirectory(self)
        if folder: db.set("usb",folder); self.go("settings")
    def backup(self):
        folder = db.get("usb","") or QFileDialog.getExistingDirectory(self)
        if folder: db.backup(folder); QMessageBox.information(self,"LA VOGUE",t("done"))
    def restore(self):
        global db
        path,_ = QFileDialog.getOpenFileName(self, t("restore"), str(DATA/"backups"), "*.db")
        if not path or QMessageBox.question(self, t("restore"), t("sure"))!=QMessageBox.Yes: return
        (DATA/"backups").mkdir(parents=True, exist_ok=True); db.backup(DATA/"backups")
        source = sqlite3.connect(path); source.backup(db.c); source.close(); db = Store(db.path); self.go("settings")

    def closeEvent(self, e):
        try:
            if db.get("usb",""): db.backup(db.get("usb",""))
        except Exception: logging.exception("usb copy")
        e.accept()

def on_error(kind, e, tb):
    if kind is Err: msg = t(str(e))
    else: logging.error("crash", exc_info=(kind,e,tb)); msg = f"{t('error')}\n{kind.__name__}: {e}"
    QMessageBox.warning(None, "LA VOGUE", msg)

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyle("Fusion")
    DATA.mkdir(parents=True, exist_ok=True); logging.basicConfig(filename=DATA/"errors.log")
    try:
        (DATA/"backups").mkdir(exist_ok=True)
        if (DATA/"stock.db").exists():  # copy before anything is changed
            src = sqlite3.connect(DATA/"stock.db"); out = sqlite3.connect(DATA/"backups"/f"lavogue_{dt.date.today():%Y%m%d}_start.db")
            src.backup(out); out.close(); src.close()
        db = Store()
    except Exception:
        logging.exception("db"); QMessageBox.critical(None,"LA VOGUE",f"Database error. See {DATA}"); sys.exit(1)
    sys.excepthook = on_error
    window = Main(); window.showMaximized(); sys.exit(app.exec())
