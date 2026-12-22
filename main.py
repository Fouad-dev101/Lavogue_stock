import sys, html, logging, datetime as dt
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QColor
from PySide6.QtWidgets import *
from db import Store, Err, DATA, show
from i18n import T, LANGS, UNITS

STYLE = """QWidget{background:#faf8f3;color:#161616;font-size:18px}
QPushButton{background:#111;color:#d4af37;padding:12px;border-radius:8px}
QPushButton#IN{background:#1e7d3c;color:white;font-size:26px;padding:22px}
QPushButton#OUT{background:#b3372b;color:white;font-size:26px;padding:22px}
QLineEdit,QComboBox,QDoubleSpinBox,QTableWidget{background:white;padding:8px}
QTableWidget::item:selected{background:#d4af37;color:#111}
QHeaderView::section{background:#111;color:#d4af37;padding:8px}"""

db = None
def lang(): return db.get("lang","ar")
def t(k): return T[k][("fr","en","ar").index(lang())]

def button(layout, key, fn):
    b = QPushButton(t(key)); b.setObjectName(key); b.clicked.connect(lambda: fn()); layout.addWidget(b)

def table(heads):
    w = QTableWidget(0, len(heads)); w.setHorizontalHeaderLabels([t(h) for h in heads])
    w.setEditTriggers(QAbstractItemView.NoEditTriggers); w.setSelectionBehavior(QAbstractItemView.SelectRows)
    w.setSelectionMode(QAbstractItemView.SingleSelection); w.verticalHeader().hide()
    w.verticalHeader().setDefaultSectionSize(48)
    w.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); return w

def fill(w, rows):
    w.setRowCount(len(rows))
    for i, r in enumerate(rows):
        for j, v in enumerate(r): w.setItem(i, j, QTableWidgetItem(str(v)))

def form(parent, title, fields):
    d = QDialog(parent); d.setWindowTitle(title); d.setMinimumWidth(460); f = QFormLayout(d)
    for label, w in fields: f.addRow(label, w)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); f.addRow(bb)
    parent.dialog = d  # keeps the typed fields alive after the window closes
    return d.exec() == QDialog.Accepted

def number(value=0):
    w = QDoubleSpinBox(); w.setDecimals(3); w.setMaximum(1000000); w.setValue(value)
    w.setStepType(QAbstractSpinBox.DefaultStepType); w.selectAll(); return w

def val(w): return f"{w.value():.3f}"

class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("LA VOGUE STOCK"); self.resize(1100, 700)
        if not db.q("SELECT 1 FROM users"):  # hidden account, no login screen
            db.q("INSERT INTO users(name,admin) VALUES('stock',1)")
        self.uid = db.q("SELECT min(id) FROM users")[0][0]; self.build()

    def build(self):
        QApplication.instance().setLayoutDirection(Qt.RightToLeft if lang()=="ar" else Qt.LeftToRight)
        w = QWidget(); l = QVBoxLayout(w); self.setCentralWidget(w)
        top = QHBoxLayout(); l.addLayout(top)
        self.search = QLineEdit(); self.search.setPlaceholderText(t("search")); top.addWidget(self.search, 1)
        self.show_ = QComboBox(); self.show_.addItems([t("all"), t("buy")])
        for _, n in db.q("SELECT id,name FROM categories"): self.show_.addItem(n)
        top.addWidget(self.show_)
        pick = QComboBox(); pick.addItems(["العربية","Français","English"]); pick.setCurrentIndex(LANGS.index(lang()))
        pick.activated.connect(lambda i: (db.set("lang", LANGS[i]), QTimer.singleShot(0, self.build)))
        top.addWidget(pick)
        big = QHBoxLayout(); l.addLayout(big)
        button(big, "IN", lambda: self.move("IN")); button(big, "OUT", lambda: self.move("OUT"))
        self.items = table(["name","qty","unit","status"]); l.addWidget(self.items)
        row = QHBoxLayout(); l.addLayout(row)
        for k in ("new","edit","undo","hist","pdf","backup"): button(row, k, getattr(self, k))
        self.search.textChanged.connect(lambda: self.refresh())
        self.show_.currentIndexChanged.connect(lambda: self.refresh()); self.refresh()

    def refresh(self):
        i = self.show_.currentIndex()
        ps = [p for p in db.products(self.search.text())
              if i == 0 or (i == 1 and p[3] <= p[5]) or p[2] == self.show_.currentText()]
        ps.sort(key=lambda p: (0 if p[3] == 0 else 1 if p[3] <= p[5] else 2, p[1].lower()))
        self.shown = ps
        self.items.clearSelection()
        keys = ["out" if p[3]==0 else "low" if p[3]<=p[5] else "ok" for p in ps]
        fill(self.items, [(p[1], show(p[3]), p[4], t(k)) for p,k in zip(ps,keys)])
        for r,k in enumerate(keys):
            self.items.item(r,3).setBackground(QColor({"out":"#f4b4b4","low":"#ffd699","ok":"#cdeccd"}[k]))

    def selected(self):
        rows = self.items.selectionModel().selectedRows()
        if not rows: raise Err("select")
        return self.shown[rows[0].row()]

    def move(self, kind):
        p = self.selected(); q = number()
        if form(self, f"{t(kind)} : {p[1]}", [(f"{t('qty')} ({p[4]})", q)]):
            db.move(p[0], kind, val(q), self.uid); self.refresh()

    def new(self):
        name, cat, unit, q, low = QLineEdit(), QComboBox(), QComboBox(), number(), number(1)
        for i, n in db.q("SELECT id,name FROM categories"): cat.addItem(n, i)
        unit.addItems(UNITS)
        if not form(self, t("new"), [(t("name"),name),(t("cat"),cat),(t("unit"),unit),(t("qty"),q),(t("min"),low)]): return
        old = db.q("SELECT id,unit FROM products WHERE name=? AND active=0", name.text().strip())
        if old:  # bring a removed product back, keeping its unit
            db.q("UPDATE products SET active=1 WHERE id=?", old[0][0])
            db.save_product(old[0][0], name.text(), cat.currentData(), old[0][1], val(low))
        else: db.save_product(None, name.text(), cat.currentData(), unit.currentText(), val(low))
        pid = db.q("SELECT id FROM products WHERE name=?", name.text().strip())[0][0]
        if q.value() > 0: db.move(pid, "FIX", val(q), self.uid, "start")
        self.refresh()

    def edit(self):
        p = self.selected(); name, q, low = QLineEdit(p[1]), number(p[3]/1000), number(p[5]/1000)
        gone = QCheckBox(t("remove"))
        if not form(self, t("edit"), [(t("name"),name),(t("qty"),q),(t("min"),low),("",gone)]): return
        db.save_product(p[0], name.text(), p[6], p[4], val(low))
        if val(q) != f"{p[3]/1000:.3f}": db.move(p[0], "FIX", val(q), self.uid, "fix")
        if gone.isChecked(): db.q("UPDATE products SET active=0 WHERE id=?", p[0])
        self.refresh()

    def undo(self):
        last = db.q("""SELECT m.pid,m.delta,m.note,p.qty,p.name FROM moves m JOIN products p ON p.id=m.pid
                       WHERE p.active=1 ORDER BY m.id DESC LIMIT 1""")
        if not last or last[0][2] == "undo": raise Err("nothing")
        pid, delta, _, qty, name = last[0]
        if QMessageBox.question(self, t("undo"), f"{name} : {'+' if delta>0 else '-'}{show(abs(delta))}") == QMessageBox.Yes:
            db.move(pid, "FIX", f"{(qty-delta)/1000:.3f}", self.uid, "undo"); self.refresh()

    def hist(self):
        d = QDialog(self); d.setWindowTitle(t("hist")); d.resize(800,500); l = QVBoxLayout(d)
        w = table(["date","name","change","qty"]); l.addWidget(w)
        fill(w, [(r[0][:16], r[1], ("+" if r[3]>0 else "-")+show(abs(r[3])), show(r[6]))
                 for r in db.history("2000-01-01","2999-12-31")]); d.exec()

    def pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "PDF", f"lavogue_{dt.date.today()}.pdf", "PDF (*.pdf)")
        if not path: return
        write_pdf(path, t("pdf"), [t(h) for h in ("name","qty","unit","status")],
                  [[self.items.item(r,c).text() for c in range(4)] for r in range(self.items.rowCount())])
        QMessageBox.information(self, "LA VOGUE", t("done"))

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
