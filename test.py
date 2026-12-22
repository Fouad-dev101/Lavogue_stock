import os, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication
import main
from db import Store, Err, show

def fails(fn, code):
    try: fn()
    except Err as e: assert str(e) == code, e
    else: raise AssertionError(code)

app = QApplication([]); d = tempfile.mkdtemp(); s = main.db = Store(f"{d}/s.db")
s.add_user("admin","1234"); s.add_user("sara","5678")
fails(lambda: s.add_user("x","1234"), "two_max")
fails(lambda: s.login("admin","no"), "bad_login")
uid, admin = s.login("admin","1234"); assert admin and not s.login("sara","5678")[1]
s.save_product(None,"Thon",1,"Paquet / رزمة","2")
fails(lambda: s.save_product(None,"thon",1,"kg","1"), "duplicate")
s.move(1,"IN","4",uid); s.move(1,"OUT","2",uid)
fails(lambda: s.move(1,"OUT","5",uid), "not_enough")
assert show(s.products()[0][3]) == "2" and len(s.history("2000-01-01","2999-01-01")) == 2
s.move(1,"FIX","0",uid,"count"); assert s.products()[0][3] == 0
s.move(1,"IN","1,5",uid)
try: s.q("DELETE FROM moves"); raise SystemExit("history not locked")
except Exception as e: assert "locked" in str(e)
for lang in ("fr","en","ar"):
    s.set("lang",lang); w = main.Main(uid, True); main.Main(2, False)
    main.write_pdf(f"{d}/{lang}.pdf", "Test", ["a"], [("Thon / تونة",)]); assert os.path.getsize(f"{d}/{lang}.pdf") > 500
copy = s.backup(d); assert Store(copy).products()[0][3] == 1500
print("ALL TESTS PASSED")
