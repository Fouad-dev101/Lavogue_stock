# LA VOGUE STOCK MANAGER

Offline Windows desktop inventory application. French is the default; English can be selected on the login screen or in Settings. No server, internet connection, Python installation or paid service is needed on the **target PC** when using the packaged executable.

## First use
1. Double-click `LA_VOGUE_STOCK_MANAGER.exe` (build it on Windows first).
2. Create the administrator username and password (at least 8 characters). No default password is shipped.
3. Add products, choose units and minimum thresholds. Record the initial stock as an entry, with a comment such as “Stock initial”. Quantities support up to three decimal places. No unit conversion is assumed.
4. Optionally create one employee account in Users. Both accounts can record entries/exits; only the administrator manages products, categories, users, settings and backups. Reports can be enabled for the employee. There is no public registration.
5. Use the dashboard, stock list, alerts, history and PDF reports. For an error, select the original movement in History and create a documented reversal as administrator. A reversal is rejected if it would make stock negative.

## Data and backups
Data is stored under `%LOCALAPPDATA%\LaVogue\StockManager\stock.sqlite3` for the current Windows account. Use the same Windows account to run the app. The log is in the same folder. Replacing the executable does not replace the database. Keep backups on a separate drive, not just on the PC. In Settings choose Backup and a new filename; existing files are never overwritten. Restore requires confirmation and makes a pre-restore copy in the data folder. Restoring also restores the accounts and settings from the backup. Keep the backup and its password safe. If startup fails, preserve the data folder and consult the log; do not delete the database to troubleshoot.

## Build on Windows
On a **development** Windows PC with Python 3.12 (including Tcl/Tk) and internet access, run `build.bat`. It installs free build dependencies, runs tests and creates `dist\LA_VOGUE_STOCK_MANAGER.exe`. Copy only the executable to the work PC. The included GitHub Actions workflow can also build it on a Windows runner; download the artifact from the successful run. The build environment needs Python; the target work PC does not. Windows may show an unknown publisher warning for an unsigned executable; verify its origin with your IT administrator. No installer or code signing certificate is included.

## Verification
Automated tests cover stock movements, rejection of negative stock, duplicate submission, permissions, reversals, backup/restore, persistence, PDF generation, language settings and transaction rollback. Test the actual Windows executable on a non-production Windows account before using real stock. GUI and Windows packaging require Windows verification; automated tests alone do not establish production readiness. Back up before updates. Do not run two copies simultaneously. The app is intended for one Windows PC, not shared network use.

## Structure
`app/core.py`: SQLite, authentication, inventory and backup services. `app/ui.py`: desktop interface. `app/reports.py`: PDF reports. `main.py`: entry point. `tests/`: automated tests. `build.bat` and `.github/workflows/windows.yml`: Windows packaging.
