import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import *
from PySide6.QtCore import QTimer
import main
from db import Store
app = QApplication([]); d = tempfile.mkdtemp(); s = main.db = Store(f"{d}/s.db")
errors = []; sys.excepthook = lambda k,e,tb: (errors.append(e), sys.__excepthook__(k,e,tb))
QMessageBox.information = QMessageBox.warning = lambda *a: None
w = main.Main(); w.show()
def click(name):
    w.centralWidget().findChild(QPushButton, name).click(); app.processEvents(); assert not errors, errors
def fill():
    dlg = app.activeModalWidget()
    edits = [e for e in dlg.findChildren(QLineEdit) if not isinstance(e.parent(), QAbstractSpinBox)]
    edits[0].setText("Café")
    boxes = dlg.findChildren(QComboBox); boxes[0].setCurrentText("Mahmoud"); boxes[3].setCurrentText("g")
    spins = dlg.findChildren(QDoubleSpinBox); spins[0].setValue(1000); spins[1].setValue(2); spins[2].setValue(250)
    dlg.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
def select(): 
    app.processEvents(); tab = w.centralWidget().findChild(QTableWidget); tab.setCurrentCell(0,0)
    tab.selectionModel().select(tab.model().index(0,0), tab.selectionModel().SelectionFlag.ClearAndSelect | tab.selectionModel().SelectionFlag.Rows); app.processEvents()
def save():
    [b for b in w.centralWidget().findChildren(QPushButton) if b.text()==main.t("save")][0].click(); app.processEvents(); assert not errors, errors
qty = lambda: main.products()[0]["qty"]
w.go("stock"); QTimer.singleShot(100, fill); click("main"); assert qty()==2000*1000, qty()
w.go("ins"); select(); save(); assert qty()==4000*1000            # everything remembered
assert main.last_in(1)[1]=="Mahmoud" and round(main.last_in(1)[2]*2000000/1e6)==250
w.go("outs"); select()
w.centralWidget().findChild(main.Qty).b.setValue(500)
w.centralWidget().findChildren(QComboBox)[0].setCurrentText("Bar"); save(); assert qty()==3500*1000
w.go("hist"); click("undo"); assert qty()==4000*1000
for lang in ("ar","fr","en"):
    s.set("lang",lang)
    for page in w.PAGES: w.go(page); app.processEvents()
    w.go("reports")
    for key in ("r_today","r_stock","r_low","r_buy","r_used","r_all"):
        for ext in ("pdf","xlsx"):
            QFileDialog.getSaveFileName = lambda *a: (f"{d}/{key}.{ext}",""); click(key+ext)
            assert os.path.getsize(f"{d}/{key}.{ext}") > 500
s.set("lang","fr"); w.resize(1200,700); w.go("ins"); select(); w.grab().save("/home/claude/new.png"); assert not errors
print("ALL TESTS PASSED")
