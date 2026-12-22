import logging, tkinter as tk
from tkinter import messagebox
from app.core import BASE
from app.ui import App

def main():
    BASE.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(filename=BASE/'application.log',level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    root=tk.Tk()
    try: App(root)
    except Exception:
        logging.exception('Startup failed'); messagebox.showerror('LA VOGUE','Démarrage impossible. Conservez les données et consultez application.log. / Startup failed. Preserve data and check application.log.'); root.destroy(); return
    root.mainloop()
if __name__=='__main__': main()
