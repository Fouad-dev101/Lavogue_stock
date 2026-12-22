@echo off
py -m pip install -r requirements.txt || exit /b 1
py -m unittest discover -s tests || exit /b 1
py -m PyInstaller --noconfirm --clean --onefile --windowed --name LA_VOGUE_STOCK_MANAGER --collect-all reportlab main.py
