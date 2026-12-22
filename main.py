import sys, html, logging, datetime as dt
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QColor
from PySide6.QtWidgets import *
from db import Store, Err, DATA, show
from i18n import T, LANGS, UNITS

STYLE = """QWidget{background:#faf8f3;color:#161616;font-size:14px}
QPushButton{background:#111;color:#d4af37;padding:9px 14px;border-radius:6px}
QTabBar::tab{background:#111;color:#d4af37;padding:11px 20px}
QTabBar::tab:selected{background:#d4af37;color:#111}
QLineEdit,QComboBox,QDateEdit,QTableWidget{background:white;padding:5px}
QHeaderView::section{background:#111;color:#d4af37;padding:7px}"""

db = None
def t(k): return T[k][LANGS.index(db.get("lang","fr"))]
def status(qty, minimum):
    k = "out" if qty == 0 else "low" if qty <= minimum else "ok"
    return t(k), {"out":"#f4b4b4","low":"#ffd699","ok":"#cdeccd"}[k]

def button(layout, key, fn):
    b = QPushButton(t(key)); b.clicked.connect(lambda: fn()); layout.addWidget(b)

def table(heads):
    w = QTableWidget(0, len(heads)); w.setHorizontalHeaderLabels([t(h) for h in heads])
    w.setEditTriggers(QAbstractItemView.NoEditTriggers); w.setSelectionBehavior(QAbstractItemView.SelectRows)
    w.setSelectionMode(QAbstractItemView.SingleSelection)
    w.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); return w

def fill(w, rows, colors=None):
    w.setRowCount(len(rows))
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            item = QTableWidgetItem(str(v))
            if colors and j == len(r)-1: item.setBackground(QColor(colors[i]))
            w.setItem(i, j, item)

def form(parent, title, fields):
    d = QDialog(parent); d.setWindowTitle(title); f = QFormLayout(d)
    for label, w in fields: f.addRow(label, w)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); f.addRow(bb)
    return d if d.exec() == QDialog.Accepted else None

def password():
    w = QLineEdit(); w.setEchoMode(QLineEdit.Password); return w

def direction(): QApplication.instance().setLayoutDirection(
    Qt.RightToLeft if db.get("lang","fr") == "ar" else Qt.LeftToRight)

class Main(QMainWindow):
    def __init__(self, uid, admin):
        super().__init__(); self.uid, self.admin = uid, admin
        self.setWindowTitle("LA VOGUE STOCK"); self.resize(1100, 700); self.build()

    def build(self):
        direction(); tabs = QTabWidget(); self.setCentralWidget(tabs)
        def page(key):
            w = QWidget(); l = QVBoxLayout(w); tabs.addTab(w, t(key)); return l
        heads = ["name","cat","qty","unit","min","status"]

        l = page("dash"); self.summary = QLabel(); self.summary.setStyleSheet("font-size:20px")
        self.alerts = table(heads); l.addWidget(self.summary); l.addWidget(self.alerts)

        l = page("stock"); self.search = QLineEdit(); self.search.setPlaceholderText(t("search"))
        self.search.textChanged.connect(lambda: self.refresh()); l.addWidget(self.search)
        self.items = table(heads); l.addWidget(self.items); row = QHBoxLayout(); l.addLayout(row)
        for k in ("IN","OUT"): button(row, k, lambda k=k: self.move(k))
        if self.admin:
            button(row, "FIX", lambda: self.move("FIX")); button(row, "new", lambda: self.product(False))
            button(row, "edit", lambda: self.product(True)); button(row, "archive", self.archive)

        l = page("hist"); row = QHBoxLayout(); l.addLayout(row)
        self.d1, self.d2 = QDateEdit(QDate.currentDate().addDays(-30)), QDateEdit(QDate.currentDate())
        for key, w in (("from",self.d1),("to",self.d2)):
            w.setCalendarPopup(True); w.setDisplayFormat("dd/MM/yyyy"); w.dateChanged.connect(lambda: self.refresh())
            row.addWidget(QLabel(t(key))); row.addWidget(w)
        button(row, "pdf_h", lambda: self.pdf(True)); button(row, "pdf_s", lambda: self.pdf(False))
        self.log = table(["date","name","type","qty","unit","before","after","by","note"]); l.addWidget(self.log)

        l = page("conf"); lang = QComboBox(); lang.addItems(["Français","English","العربية"])
        lang.setCurrentIndex(LANGS.index(db.get("lang","fr"))); l.addWidget(lang)
        lang.activated.connect(lambda i: (db.set("lang", LANGS[i]), self.build()))
        if self.admin:
            for k, fn in (("add_user",self.user),("add_cat",self.category),("backup",self.backup)): button(l, k, fn)
        l.addStretch(); self.refresh()

    def rows(self, text=""):
        out, colors = [], []
        for p in db.products(text):
            s, c = status(p[3], p[5]); out.append((p[1],p[2],show(p[3]),p[4],show(p[5]),s)); colors.append(c)
        return out, colors

    def history(self):
        return [(a,n,t(k),("+" if d>0 else "-" if d<0 else "")+show(abs(d)),u,show(b),show(x),who,note)
                for a,n,k,d,u,b,x,who,note in db.history(self.d1.date().toString("yyyy-MM-dd"),
                                                         self.d2.date().toString("yyyy-MM-dd"))]

    def refresh(self):
        ps = db.products(); today = dt.date.today().isoformat(); h = db.history(today, today)
        count = lambda k: sum(r[2]==k for r in h)
        self.summary.setText("    |    ".join(f"{t(k)}: {v}" for k,v in (
            ("total",len(ps)), ("low",sum(0<p[3]<=p[5] for p in ps)), ("out",sum(p[3]==0 for p in ps)),
            ("today_in",count("IN")), ("today_out",count("OUT")))))
        rows, colors = self.rows(self.search.text()); fill(self.items, rows, colors)
        self.ids = [p[0] for p in db.products(self.search.text())]
        rows, colors = self.rows(); bad = [i for i,p in enumerate(ps) if p[3] <= p[5]]
        fill(self.alerts, [rows[i] for i in bad], [colors[i] for i in bad]); fill(self.log, self.history())

    def selected(self):
        i = self.items.currentRow()
        if not self.items.selectedItems() or i < 0: raise Err("select")
        return next(p for p in db.products() if p[0] == self.ids[i])

    def move(self, kind):
        p = self.selected(); qty, note = QLineEdit(), QLineEdit()
        if form(self, f"{t(kind)} : {p[1]}", [(f"{t('qty')} ({p[4]})",qty), (t("note"),note)]) and \
           QMessageBox.question(self, t(kind), f"{p[1]} : {qty.text()} {p[4]}\n{t('sure')}") == QMessageBox.Yes:
            db.move(p[0], kind, qty.text(), self.uid, note.text()); self.refresh()

    def product(self, editing):
        p = self.selected() if editing else None
        name, cat, unit, low = QLineEdit(), QComboBox(), QComboBox(), QLineEdit("0")
        for i, n in db.q("SELECT id,name FROM categories"): cat.addItem(n, i)
        unit.addItems(UNITS)
        if p:
            name.setText(p[1]); cat.setCurrentIndex(cat.findData(p[6])); unit.setCurrentText(p[4]); low.setText(show(p[5]))
            unit.setEnabled(False)  # changing the unit would corrupt history
        if form(self, t("edit" if p else "new"), [(t("name"),name),(t("cat"),cat),(t("unit"),unit),(t("min"),low)]):
            db.save_product(p[0] if p else None, name.text(), cat.currentData(), unit.currentText(), low.text())
            self.refresh()

    def archive(self):
        p = self.selected()
        if QMessageBox.question(self, p[1], t("sure")) == QMessageBox.Yes:
            db.q("UPDATE products SET active=0 WHERE id=?", p[0]); self.refresh()

    def user(self):
        n, pw = QLineEdit(), password()
        if form(self, t("add_user"), [(t("user"),n),(t("pw"),pw)]): db.add_user(n.text(), pw.text())

    def category(self):
        n, ok = QInputDialog.getText(self, t("add_cat"), t("cat"))
        if ok and n.strip(): db.q("INSERT OR IGNORE INTO categories(name) VALUES(?)", n.strip())

    def backup(self):
        folder = QFileDialog.getExistingDirectory(self)
        if folder: QMessageBox.information(self, t("done"), str(db.backup(folder)))

    def pdf(self, movements):
        path, _ = QFileDialog.getSaveFileName(self, "PDF", f"lavogue_{dt.date.today()}.pdf", "PDF (*.pdf)")
        if not path: return
        if movements:
            heads, rows = ["date","name","type","qty","unit","before","after","by","note"], self.history()
            title = f"{t('hist')} : {self.d1.date().toString('dd/MM/yyyy')} - {self.d2.date().toString('dd/MM/yyyy')}"
        else: heads, rows, title = ["name","cat","qty","unit","min","status"], self.rows()[0], t("pdf_s")
        write_pdf(path, title, [t(h) for h in heads], rows)
        QMessageBox.information(self, t("done"), path)

def write_pdf(path, title, heads, rows):
    rtl = db.get("lang","fr") == "ar"
    tr = lambda r, tag: "<tr>" + "".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in r) + "</tr>"
    doc = QTextDocument()
    doc.setHtml(f"<div dir='{'rtl' if rtl else 'ltr'}'><h1>LA VOGUE</h1><h3>{title}</h3>"
                f"<p>{dt.datetime.now():%d/%m/%Y %H:%M} ({len(rows)})</p>"
                f"<table border='1' cellspacing='0' cellpadding='4' width='100%'>{tr(heads,'th')}"
                + "".join(tr(r,'td') for r in rows) + "</table></div>")
    w = QPdfWriter(path); w.setPageSize(QPageSize(QPageSize.A4)); w.setResolution(96)
    doc.print_(w)

def login():
    first = not db.q("SELECT 1 FROM users")
    while True:
        direction(); d = QDialog(); d.setWindowTitle("LA VOGUE"); f = QFormLayout(d)
        lang = QComboBox(); lang.addItems(["Français","English","العربية"]); lang.setCurrentIndex(LANGS.index(db.get("lang","fr")))
        lang.activated.connect(lambda i: (db.set("lang",LANGS[i]), d.done(2)))
        name, pw = QLineEdit(), password(); go = QPushButton(t("create" if first else "login")); go.clicked.connect(d.accept)
        for label, w in (("",lang),(t("user"),name),(t("pw"),pw),("",go)): f.addRow(label, w)
        r = d.exec()
        if r == 0: return None
        if r == 2: continue
        try:
            if first: db.add_user(name.text(), pw.text()); first = False
            return db.login(name.text(), pw.text())
        except Err as e: QMessageBox.warning(None, "LA VOGUE", t(str(e)))

def on_error(kind, e, tb):
    if kind is Err: msg = t(str(e))
    else: logging.error("crash", exc_info=(kind, e, tb)); msg = t("error")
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
    user = login()
    if user:
        window = Main(*user); window.show(); sys.exit(app.exec())
