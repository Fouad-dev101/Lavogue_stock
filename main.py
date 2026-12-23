import sys, html, logging, datetime as dt
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QColor
from PySide6.QtWidgets import *
from openpyxl import Workbook
from openpyxl.styles import Font
from db import Store, Err, DATA, show, milli
from i18n import T, LANGS, UNITS

STYLE = """QWidget{background:#fbfaf7;color:#222;font-family:'Segoe UI';font-size:17px}
QLabel{background:transparent}
QPushButton{background:white;border:1px solid #d6d3cc;padding:10px 16px;border-radius:4px}
QPushButton:hover{border-color:#9a7b22}
QLineEdit,QComboBox,QDoubleSpinBox,QTableWidget{background:white;border:1px solid #d6d3cc;padding:8px;border-radius:4px}
QHeaderView::section{background:#efece4;color:#222;border:0;padding:9px}"""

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

def form(parent, title, fields, check=None):
    d = QDialog(parent); d.setWindowTitle(title); d.setMinimumWidth(460); f = QFormLayout(d)
    for label, w in fields: f.addRow(label, w)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(t("yes")); bb.button(QDialogButtonBox.Cancel).setText(t("cancel"))
    def accept():
        try:
            if check: check()
            d.accept()
        except Err as e: QMessageBox.warning(d, "LA VOGUE", t(str(e)))  # window stays open, nothing is lost
    bb.accepted.connect(accept); bb.rejected.connect(d.reject); f.addRow(bb)
    parent.dialog = d
    return d.exec() == QDialog.Accepted

def names(kind, current=""):
    w = QComboBox(); w.setEditable(True); w.addItems(db.names(kind)); w.setCurrentText(current); return w

def number(value=0):
    w = QDoubleSpinBox(); w.setDecimals(3); w.setMaximum(1000000); w.setValue(value); w.selectAll(); return w
def val(w): return f"{w.value():.3f}"

HIST = ["date","name","change","qty","who","price","amount"]

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("LA VOGUE STOCK"); self.resize(1100, 700)
        if not db.q("SELECT 1 FROM users"): db.q("INSERT INTO users(name,admin) VALUES('stock',1)")
        self.uid = db.q("SELECT min(id) FROM users")[0][0]; self.go("home")

    def go(self, page):
        self.page, self.cat, self.text = page, 0, ""; self.build()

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
        fill = {"ins":"#245c3a", "outs":"#8c2f27"}
        for i, k in enumerate(("ins","outs","stock","dash","hist","reports")):
            box = QVBoxLayout(); b = btn(box, t(k), lambda k=k: self.go(k), None, 160); b.setObjectName(k)
            b.setStyleSheet(f"background:{fill.get(k,'white')};color:{'white' if k in fill else '#222'};font-size:28px")
            g.addLayout(box, i//3, i%3)
        ps = db.products(); foot = QLabel(f"{t('low')} : {sum(state(p)=='low' for p in ps)}      {t('out')} : {sum(state(p)=='out' for p in ps)}")
        foot.setAlignment(Qt.AlignCenter); l.addWidget(foot)

    def cards(self, l, click):
        row = QHBoxLayout(); l.addLayout(row)
        search = QLineEdit(self.text); search.setPlaceholderText(t("search")); row.addWidget(search, 1)
        cats = QComboBox(); cats.addItem(t("all"), 0); row.addWidget(cats)
        for i, n in db.q("SELECT id,name FROM categories"): cats.addItem(n, i)
        cats.setCurrentIndex(cats.findData(self.cat))
        area = QScrollArea(); area.setWidgetResizable(True); l.addWidget(area, 1)
        def fill():
            self.text, self.cat = search.text(), cats.currentData()
            inner = QWidget(); g = QGridLayout(inner); g.setAlignment(Qt.AlignTop)
            ps = [p for p in db.products(self.text) if self.cat in (0, p[6])]
            for n, p in enumerate(sorted(ps, key=lambda p: (["out","low","ok"].index(state(p)), p[1]))):
                box = QVBoxLayout(); b = btn(box, f"{p[1]}\n{show(p[3])}  {p[4]}", lambda p=p: click(p), None, 100)
                b.setObjectName(f"p{p[0]}")
                b.setStyleSheet("border-left:8px solid " + {"out":"#b91c1c","low":"#d97706","ok":"#15803d"}[state(p)])
                g.addLayout(box, n//3, n%3)
            area.setWidget(inner)
        search.textChanged.connect(lambda: fill()); cats.currentIndexChanged.connect(lambda: fill()); fill()

    def stock(self, l, top):
        btn(top, t("new"), self.new).setObjectName("new"); self.cards(l, self.edit)

    def ins(self, l, top): self.entry(l, top, "IN")
    def outs(self, l, top): self.entry(l, top, "OUT")

    def entry(self, l, top, kind):
        if kind == "IN": btn(top, t("new"), self.new).setObjectName("new")
        btn(top, t("undo"), self.undo).setObjectName("undo")
        l.addWidget(QLabel(t("pick"))); self.cards(l, lambda p: self.record(p, kind))

    def record(self, p, kind):
        last_qty, last_who, last_price = db.last(p[0], kind)
        who, q = names(kind, last_who), number(last_qty/1000)
        paid = number(last_qty*last_price/1000000); paid.setDecimals(2)
        unit = [last_price/1000]
        fields = [(t("who_in" if kind=="IN" else "who_out"), who), (f"{t('qty')} ({p[4]})", q)]
        if kind == "IN":
            fields.append((t("paid"), paid))
            q.valueChanged.connect(lambda v: paid.setValue(v*unit[0]))  # price follows the quantity
            paid.editingFinished.connect(lambda: unit.__setitem__(0, paid.value()/q.value() if q.value() else 0))
        def save():
            if not who.currentText().strip(): raise Err("need_who")
            price = paid.value()/q.value() if kind=="IN" and q.value() else 0
            db.move(p[0], kind, val(q), self.uid, "", who.currentText(), str(price))
        if form(self, p[1], fields, save): self.build()

    def new(self):
        name, cat, unit, q, low = QLineEdit(), QComboBox(), QComboBox(), number(), number(1)
        for i, n in db.q("SELECT id,name FROM categories"): cat.addItem(n, i)
        unit.addItems(UNITS); buying = self.page == "ins"
        who, paid = names("IN"), number(); paid.setDecimals(2)
        fields = [(t("name"),name),(t("cat"),cat),(t("unit"),unit),(t("qty"),q),(t("min"),low)]
        if buying: fields[:0] = [(t("who_in"), who)]; fields.insert(5, (t("paid"), paid))
        def save():
            if buying and not who.currentText().strip(): raise Err("need_who")
            old = db.q("SELECT id,unit FROM products WHERE name=? AND active=0", name.text().strip())
            if old: db.q("UPDATE products SET active=1 WHERE id=?", old[0][0])
            db.save_product(old[0][0] if old else None, name.text(), cat.currentData(),
                            old[0][1] if old else unit.currentText(), val(low))
            pid = db.q("SELECT id FROM products WHERE name=?", name.text().strip())[0][0]
            if q.value() > 0:
                if buying: db.move(pid, "IN", val(q), self.uid, "", who.currentText(), str(paid.value()/q.value()))
                else: db.move(pid, "FIX", val(q), self.uid, "start")
        if form(self, t("new"), fields, save): self.build()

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
        return [(r[0][:16], r[1], ("+" if r[3]>0 else "-")+show(abs(r[3])), show(r[6]), r[9] or "",
                 f"{r[10]/1000:.2f}" if r[10] else "", f"{r[3]*r[10]/1000000:.2f}" if r[10] else "")
                for r in db.history(start,end)]

    def dash(self, l, top):
        today = dt.date.today(); ps = db.products()
        value = sum(p[3]*db.last_price(p[0]) for p in ps)/1000000
        row = QHBoxLayout(); l.addLayout(row)
        for k, v, c in (("total",len(ps),"#2563eb"), ("low",sum(state(p)=="low" for p in ps),"#c2410c"),
                        ("out",sum(state(p)=="out" for p in ps),"#b91c1c"), ("value",f"{value:.2f}","#15803d")):
            btn(row, f"{v}\n{t(k)}", lambda: None, c, 110)
        tables = QHBoxLayout(); l.addLayout(tables)
        for title, heads, rows in (("buy", ["name","qty","unit","status"], self.rows(True)),
                ("month", ["who_in","amount"], [(w, f"{m:.2f}") for w, m in db.spending(today.replace(day=1).isoformat())])):
            box = QVBoxLayout(); tables.addLayout(box); box.addWidget(QLabel(t(title))); box.addWidget(table(heads, rows))

    def hist(self, l, top):
        btn(top, t("undo"), self.undo).setObjectName("undo")
        w = table(HIST, self.moves()); l.addWidget(w)
        for i in range(w.rowCount()):
            w.item(i,2).setBackground(QColor("#dcfce7" if w.item(i,2).text()[0]=="+" else "#fecaca"))

    def undo(self):
        last = db.q("""SELECT m.pid,m.delta,m.note,p.qty,p.name,m.who,m.price FROM moves m JOIN products p ON p.id=m.pid
                       WHERE p.active=1 ORDER BY m.id DESC LIMIT 1""")
        if not last or last[0][2] == "undo": raise Err("nothing")
        pid, delta, _, qty, name, who, price = last[0]
        if form(self, t("undo"), [(name, QLabel(("+" if delta>0 else "-")+show(abs(delta))))]):
            db.move(pid, "FIX", f"{(qty-delta)/1000:.3f}", self.uid, "undo", who, str(price/1000)); self.build()

    def reports(self, l, top):
        today = dt.date.today().isoformat(); stock = ["name","qty","unit","status"]
        for k, c, heads, rows in (("pdf",None,stock,lambda: self.rows()),
                ("pdf_buy",None,stock,lambda: self.rows(True)),
                ("pdf_day",None,HIST,lambda: self.moves(today,today))):
            btn(l, t(k), lambda k=k, h=heads, r=rows: self.pdf(k, h, r()), c, 100).setObjectName(k)
        btn(l, t("excel"), self.excel, "#245c3a", 100).setObjectName("excel")
        btn(l, t("backup"), self.backup, None, 100).setObjectName("backup"); l.addStretch()

    def pdf(self, key, heads, rows):
        path, _ = QFileDialog.getSaveFileName(self, "PDF", f"lavogue_{dt.date.today()}.pdf", "PDF (*.pdf)")
        if path: write_pdf(path, t(key), [t(h) for h in heads], rows); QMessageBox.information(self, "LA VOGUE", t("done"))

    def excel(self):
        path, _ = QFileDialog.getSaveFileName(self, "Excel", f"lavogue_{dt.date.today()}.xlsx", "Excel (*.xlsx)")
        if not path: return
        def num(v):
            try: return float(v)
            except ValueError: return v
        book = Workbook(); book.remove(book.active)
        for key, heads, rows, numeric in (("stock", ["name","qty","unit","status"], self.rows(), {1}),
                ("buy", ["name","qty","unit","status"], self.rows(True), {1}), ("hist", HIST, self.moves(), {2,3,5,6})):
            sheet = book.create_sheet(t(key)[:31]); sheet.sheet_view.rightToLeft = lang() == "ar"
            sheet.append([t(h) for h in heads])
            for r, row in enumerate(rows, 2):
                for c, v in enumerate(row, 1):
                    cell = sheet.cell(r, c, num(v) if c-1 in numeric and v != "" else v)
                    if isinstance(cell.value, str): cell.data_type = "s"  # typed text is never a formula
            for cell in sheet[1]: cell.font = Font(bold=True); sheet.column_dimensions[cell.column_letter].width = 24
            sheet.freeze_panes = "A2"
        book.save(path); QMessageBox.information(self, "LA VOGUE", t("done"))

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
