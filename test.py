# presses every button, with the dialogs auto-answered
import os, tempfile, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
import main
from db import Store

app = QApplication([]); d = tempfile.mkdtemp(); s = main.db = Store(f"{d}/s.db")
errors = []; sys.excepthook = lambda k, e, tb: (errors.append(f"{k.__name__}:{e}"), sys.__excepthook__(k, e, tb))
def answer(parent, title, fields):
    for _, w in fields:
        if isinstance(w, QLineEdit) and not w.text(): w.setText("Thon")
        if isinstance(w, QDoubleSpinBox): w.setValue(w.value() or 3)
    return True
main.form = answer
QMessageBox.question = lambda *a: QMessageBox.Yes
QMessageBox.information = QMessageBox.warning = lambda *a: None
QFileDialog.getSaveFileName = lambda *a: (f"{d}/l.pdf", "")
QFileDialog.getExistingDirectory = lambda *a: d
QDialog.exec = lambda self: 0
w = main.Main(); w.show(); app.processEvents(); press = lambda k: w.findChild(QPushButton, k).click()
qty = lambda: s.products()[0][3]
press("new"); assert qty() == 3000
for key, expected in (("IN",6000),("OUT",3000),("undo",6000),("edit",6000)):
    app.processEvents()
    QTest.mouseClick(w.items.viewport(), Qt.LeftButton, Qt.NoModifier, w.items.visualItemRect(w.items.item(0,0)).center())
    press(key); assert qty() == expected, (key, qty(), errors)
for k in ("hist","pdf","backup"): press(k)
for lang in main.LANGS:
    s.set("lang", lang); w.build(); w.show_.setCurrentIndex(1); w.show_.setCurrentIndex(0); press("pdf")
assert not errors, errors
assert os.path.getsize(f"{d}/l.pdf") > 500
assert main.t("name") == "Product"
s.set("lang","ar"); app.setStyle("Fusion"); app.setStyleSheet(main.STYLE); w.build(); w.resize(1100,600); app.processEvents(); assert main.t("name") == "المنتج"; w.grab().save("/home/claude/shot.png")
print("ALL TESTS PASSED")
