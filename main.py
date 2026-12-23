import sys, html, logging, datetime as dt
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QColor
from PySide6.QtWidgets import *
from db import Store, Err, DATA, show, milli
from i18n import T, LANGS, UNITS

STYLE = """QWidget{background:#f6f7fb;color:#161616;font-size:18px}
QLabel{background:transparent}
QPushButton{background:white;border:1px solid #d5d8e0;padding:12px 18px;border-radius:12px}
QLineEdit,QComboBox,QDoubleSpinBox,QTableWidget,QListWidget{background:white;padding:8px;border-radius:8px}
QHeaderView::section{background:#111;color:#d4af37;padding:8px}"""

db = None
def lang(): return db.get("lang","ar")
def t(k): return T[k][("fr","en","ar").index(lang())]
def state(p): return "out" if p[3]==0 else "low" if p[3]<=p[5] else "ok"
TINT = {"out":"#fecaca","low":"#fed7aa","ok":"#dcfce7"}

def btn(layout, text, fn, color=None, high=0):
    b = QPushButton(text); b.clicked.connect(lambda: fn())
    if color: b.setStyleSheet(f"background:{color};color:white;border:0;font-weight:bold")
    if high: b.setMinimumHeight(high)
    layout.addWidget(b); return b

def table(heads, rows):
    w = QTableWidget(len(rows), len(heads)); w.setHorizontalHeaderLabels([t(h) for h in heads])
    w.setEditTriggers(QAbstractItemView.NoEditTriggers); w.verticalHeader().hide()
    w.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    for i, r in enumerate(rows):
        for j, v in enumerate(r): w.setItem(i, j, QTableWidgetItem(str(v)))
    return w

def form(parent, title, fields):
    d = QDialog(parent); d.setWindowTitle(title); d.setMinimumWidth(460); f = QFormLayout(d)
    for label, w in fields: f.addRow(label, w)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(t("yes")); bb.button(QDialogButtonBox.Cancel).setText(t("cancel"))
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); f.addRow(bb)
    parent.dialog = d  # keeps the typed fields alive after the window closes
    return d.exec() == QDialog.Accepted

def number(value=0):
    w = QDoubleSpinBox(); w.setDecimals(3); w.setMaximum(1000000); w.setValue(value); w.selectAll(); return w
def val(w): return f"{w.value():.3f}"

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("LA VOGUE STOCK"); self.resize(1100, 700)
        if not db.q("SELECT 1 FROM users"): db.q("INSERT INTO users(name,admin) VALUES('stock',1)")
        self.uid = db.q("SELECT min(id) FROM users")[0][0]; self.go("home")

    def go(self, page):
        self.page, self.cart, self.cat, self.text = page, {}, 0, ""; self.build()

    def build(self):
        QApplication.instance().setLayoutDirection(Qt.RightToLeft if lang()=="ar" else Qt.LeftToRight)
        w = QWidget(); l = QVBoxLayout(w); self.setCentralWidget(w)
        top = QHBoxLayout(); l.addLayout(top)
        if self.page != "home": btn(top, t("back"), lambda: self.go("home"))
        title = QLabel("LA VOGUE" + ("" if self.page=="home" else "  •  " + t(self.page)))
        title.setStyleSheet("background:#111;color:#d4af37;font-size:26px;font-weight:bold;padding:14px;border-radius:12px")
        top.addWidget(title, 1)
        getattr(self, self.page)(l, top)

    def home(self, l, top):
        pick = QComboBox(); pick.addItems(["العربية","Français","English"]); pick.setCurrentIndex(LANGS.index(lang()))
        pick.activated.connect(lambda i: (db.set("lang", LANGS[i]), QTimer.singleShot(0, self.build)))
        top.addWidget(pick); g = QGridLayout(); l.addLayout(g, 1)
        tiles = [("dash","📊","#2563eb"),("stock","📦","#7c3aed"),("ins","📥","#16a34a"),
                 ("outs","📤","#dc2626"),("hist","🕘","#ea580c"),("reports","📄","#0d9488")]
        for i, (k, icon, color) in enumerate(tiles):
            box = QVBoxLayout(); b = btn(box, f"{icon}\n{t(k)}", lambda k=k: self.go(k), color, 190)
            b.setObjectName(k); b.setStyleSheet(b.styleSheet()+";font-size:32px"); g.addLayout(box, i//3, i%3)

    def cards(self, l, click):
        """search + colored category buttons + one card per product"""
        search = QLineEdit(self.text); search.setPlaceholderText(t("search")); l.addWidget(search)
        chips = QHBoxLayout(); l.addLayout(chips)
        for i, n in [(0, t("all"))] + db.q("SELECT id,name FROM categories"):
            btn(chips, n.split(" / ")[-1 if lang()=="ar" else 0], lambda i=i: (setattr(self,"cat",i), fill()),
                "#111" if i == 0 else "#4f46e5")
        area = QScrollArea(); area.setWidgetResizable(True); l.addWidget(area, 1)
        def fill():
            inner = QWidget(); g = QGridLayout(inner); g.setAlignment(Qt.AlignTop)
            ps = [p for p in db.products(self.text) if self.cat in (0, p[6])]
            for n, p in enumerate(sorted(ps, key=lambda p: (["out","low","ok"].index(state(p)), p[1]))):
                box = QVBoxLayout()
                b = btn(box, f"{p[1]}\n{show(p[3])}  {p[4]}\n{t(state(p))}", lambda p=p: click(p), None, 120)
                b.setObjectName(f"p{p[0]}"); b.setStyleSheet(f"background:{TINT[state(p)]};font-weight:bold")
                g.addLayout(box, n//3, n%3)
            area.setWidget(inner)
        search.textChanged.connect(lambda s: (setattr(self,"text",s), fill())); fill()

    def stock(self, l, top):
        btn(top, t("new"), self.new, "#7c3aed").setObjectName("new"); self.cards(l, self.edit)

    def ins(self, l, top): self.entry(l, top, "IN", "#16a34a")
    def outs(self, l, top): self.entry(l, top, "OUT", "#dc2626")

    def entry(self, l, top, kind, color):
        if kind == "IN": btn(top, t("new"), self.new, "#7c3aed")
        row = QHBoxLayout(); l.addLayout(row, 1); left, right = QVBoxLayout(), QVBoxLayout()
        row.addLayout(left, 3); row.addLayout(right, 1)
        hint = QLabel(t("tap")); hint.setWordWrap(True); right.addWidget(hint)
        basket = QListWidget(); right.addWidget(basket, 1)
        def draw():
            basket.clear()
            for p, q in self.cart.values(): basket.addItem(f"✖  {p[1]} : {show(q)} {p[4]}")
        def add(p):
            q = number(1); quick = QWidget(); h = QHBoxLayout(quick)
            for n in (1,5,10): btn(h, f"+{n}", lambda n=n: q.setValue(q.value()+n))
            if form(self, f"{p[1]} ({show(p[3])} {p[4]})", [(t("qty"),q), ("",quick)]):
                total = milli(val(q)) + self.cart.get(p[0], (p,0))[1]
                if total == 0: raise Err("bad_qty")
                if kind == "OUT" and total > p[3]: raise Err("not_enough")
                self.cart[p[0]] = (p, total); draw()
        def remove(item):
            del self.cart[list(self.cart)[basket.row(item)]]; QTimer.singleShot(0, draw)
        def save():
            for pid, (p, q) in self.cart.items(): db.move(pid, kind, show(q), self.uid)
            if self.cart: QMessageBox.information(self, "LA VOGUE", t("done")); self.go("home")
        draw(); basket.itemClicked.connect(remove)
        btn(right, t("save"), save, color, 80).setObjectName("save"); self.cards(left, add)

    def new(self):
        name, cat, unit, q, low = QLineEdit(), QComboBox(), QComboBox(), number(), number(1)
        for i, n in db.q("SELECT id,name FROM categories"): cat.addItem(n, i)
        unit.addItems(UNITS)
        if not form(self, t("new"), [(t("name"),name),(t("cat"),cat),(t("unit"),unit),(t("qty"),q),(t("min"),low)]): return
        old = db.q("SELECT id,unit FROM products WHERE name=? AND active=0", name.text().strip())
        if old: db.q("UPDATE products SET active=1 WHERE id=?", old[0][0])
        db.save_product(old[0][0] if old else None, name.text(), cat.currentData(),
                        old[0][1] if old else unit.currentText(), val(low))
        pid = db.q("SELECT id FROM products WHERE name=?", name.text().strip())[0][0]
        if q.value() > 0: db.move(pid, "FIX", val(q), self.uid, "start")
        self.build()

    def edit(self, p):
        name, cat, q, low, gone = QLineEdit(p[1]), QComboBox(), number(p[3]/1000), number(p[5]/1000), QCheckBox(t("remove"))
        for i, n in db.q("SELECT id,name FROM categories"): cat.addItem(n, i)
        cat.setCurrentIndex(cat.findData(p[6]))
        if not form(self, t("edit"), [(t("name"),name),(t("cat"),cat),(t("qty"),q),(t("min"),low),("",gone)]): return
        db.save_product(p[0], name.text(), cat.currentData(), p[4], val(low))
        if val(q) != f"{p[3]/1000:.3f}": db.move(p[0], "FIX", val(q), self.uid, "fix")
        if gone.isChecked(): db.q("UPDATE products SET active=0 WHERE id=?", p[0])
        self.build()

    def rows(self, buy=False):
        return [(p[1], show(p[3]), p[4], t(state(p))) for p in db.products() if not buy or state(p) != "ok"]

    def moves(self, start="2000-01-01", end="2999-12-31"):
        return [(r[0][:16], r[1], ("+" if r[3]>0 else "-")+show(abs(r[3])), show(r[6])) for r in db.history(start,end)]

    def dash(self, l, top):
        today = dt.date.today().isoformat(); h = db.history(today, today); ps = db.products()
        row = QHBoxLayout(); l.addLayout(row)
        for k, v, c in (("total",len(ps),"#2563eb"), ("low",sum(state(p)=="low" for p in ps),"#ea580c"),
                        ("out",sum(state(p)=="out" for p in ps),"#dc2626"),
                        ("ins",sum(r[2]=="IN" for r in h),"#16a34a"), ("outs",sum(r[2]=="OUT" for r in h),"#0d9488")):
            btn(row, f"{v}\n{t(k)}", lambda: None, c, 110)
        l.addWidget(QLabel(t("buy"))); l.addWidget(table(["name","qty","unit","status"], self.rows(True)))

    def hist(self, l, top):
        btn(top, t("undo"), self.undo, "#ea580c").setObjectName("undo")
        w = table(["date","name","change","qty"], self.moves()); l.addWidget(w)
        for i in range(w.rowCount()):
            w.item(i,2).setBackground(QColor("#dcfce7" if w.item(i,2).text()[0]=="+" else "#fecaca"))

    def undo(self):
        last = db.q("""SELECT m.pid,m.delta,m.note,p.qty,p.name FROM moves m JOIN products p ON p.id=m.pid
                       WHERE p.active=1 ORDER BY m.id DESC LIMIT 1""")
        if not last or last[0][2] == "undo": raise Err("nothing")
        pid, delta, _, qty, name = last[0]
        if form(self, t("undo"), [(name, QLabel(("+" if delta>0 else "-")+show(abs(delta))))]):
            db.move(pid, "FIX", f"{(qty-delta)/1000:.3f}", self.uid, "undo"); self.build()

    def reports(self, l, top):
        today = dt.date.today().isoformat(); stock = ["name","qty","unit","status"]
        for k, c, heads, rows in (("pdf","#2563eb",stock,lambda: self.rows()),
                ("pdf_buy","#ea580c",stock,lambda: self.rows(True)),
                ("pdf_day","#0d9488",["date","name","change","qty"],lambda: self.moves(today,today))):
            btn(l, t(k), lambda k=k, h=heads, r=rows: self.pdf(k, h, r()), c, 100).setObjectName(k)
        btn(l, t("backup"), self.backup, "#111", 100).setObjectName("backup"); l.addStretch()

    def pdf(self, key, heads, rows):
        path, _ = QFileDialog.getSaveFileName(self, "PDF", f"lavogue_{dt.date.today()}.pdf", "PDF (*.pdf)")
        if path: write_pdf(path, t(key), [t(h) for h in heads], rows); QMessageBox.information(self, "LA VOGUE", t("done"))

    def backup(self):
        folder = QFileDialog.getExistingDirectory(self)
        if folder: db.backup(folder); QMessageBox.information(self, "LA VOGUE", t("done"))

def write_pdf(path, title, heads, rows):
    rtl = lang() == "ar"
    tr = lambda r, tag: "<tr>" + "".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in r) + "</tr>"
    doc = QTextDocument()
    doc.setHtml(f"<div dir='{'rtl' if rtl else 'ltr'}'><h1>LA VOGUE</h1><h3>{title}</h3>"
                f"<p>{dt.datetime.now():%d/%m/%Y %H:%M} ({len(rows)})</p>"
                f"<table border='1' cellspacing='0' cellpadding='4' width='100%'>{tr(heads,'th')}"
                + "".join(tr(r,'td') for r in rows) + "</table></div>")
    w = QPdfWriter(path); w.setPageSize(QPageSize(QPageSize.A4)); w.setResolution(96)
    doc.print_(w)

def on_error(kind, e, tb):
    if kind is Err: msg = t(str(e))
    else: logging.error("crash", exc_info=(kind, e, tb)); msg = f"{t('error')}\n{kind.__name__}: {e}"
    QMessageBox.warning(None, "LA VOGUE", msg)

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(STYLE)
    DATA.mkdir(parents=True, exist_ok=True); logging.basicConfig(filename=DATA/"errors.log")
    try:
        db = Store(); (DATA/"backups").mkdir(exist_ok=True)
        if not list((DATA/"backups").glob(f"lavogue_{dt.date.today():%Y%m%d}*")): db.backup(DATA/"backups")
    except Exception:
        logging.exception("db"); QMessageBox.critical(None, "LA VOGUE", f"Database error. See {DATA}"); sys.exit(1)
    sys.excepthook = on_error
    window = Main(); window.showMaximized(); sys.exit(app.exec())
