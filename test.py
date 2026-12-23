# real dialogs: a timer fills them and presses OK
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import *
from PySide6.QtCore import QTimer
import main
from db import Store
app = QApplication([]); d = tempfile.mkdtemp(); s = main.db = Store(f"{d}/s.db")
errors = []; sys.excepthook = lambda k,e,tb: (errors.append(f"{k.__name__}: {e}"), sys.__excepthook__(k,e,tb))
QMessageBox.information = QMessageBox.warning = lambda *a: None
QFileDialog.getSaveFileName = lambda *a: (f"{d}/l.pdf", "")
QFileDialog.getExistingDirectory = lambda *a: d
def ok():
    dlg = app.activeModalWidget()
    for w in dlg.findChildren(QLineEdit):
        if not w.text() and not isinstance(w.parent(), QAbstractSpinBox): w.setText("Thon")
    for w in dlg.findChildren(QDoubleSpinBox):
        if not w.value(): w.setValue(3)
    dlg.accept()
w = main.Main(); w.show()
def who(): w.centralWidget().findChild(QComboBox, "who").setCurrentText("Ali")
def press(name, dialog=False):
    app.processEvents()
    if dialog: QTimer.singleShot(100, ok)
    w.centralWidget().findChild(QPushButton, name).click(); app.processEvents()
    assert not errors, errors
qty = lambda: s.products()[0][3]
for lang in ("ar","fr","en"):
    s.set("lang", lang); w.go("home")
    press("stock")
    if not s.products(): press("new", True); assert qty() == 3000
    start = qty()
    press("p1", True); assert qty() == start   # editing without a change
    w.go("home"); press("ins"); who(); press("p1", True); press("p1", True); press("save"); assert qty() == start+2000
    press("outs"); who(); press("p1", True); press("save"); assert qty() == start+1000
    press("hist"); press("undo", True); assert qty() == start+2000
    w.go("home"); press("reports")
    for k in ("pdf","pdf_buy","pdf_day","backup"): press(k)
    w.go("home"); press("dash")
h = s.history("2000-01-01","2999-01-01")
assert any(r[2]=="IN" and r[9]=="Ali" and r[10]>0 for r in h)
assert s.spending("2000-01-01")[0][0] == "Ali" and len(Store(s.path).history("2000-01-01","2999-01-01")) == len(h)
assert os.path.getsize(f"{d}/l.pdf") > 500
s.set("lang","fr"); app.setStyle("Fusion"); app.setStyleSheet(main.STYLE); w.resize(1100,650)
for page in ("home","ins","dash"):
    w.go(page); app.processEvents(); app.processEvents(); w.grab().save(f"/home/claude/{page}.png")
print("ALL TESTS PASSED")
