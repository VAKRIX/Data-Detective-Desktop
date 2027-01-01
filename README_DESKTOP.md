# Data Detective Desktop

PySide6 desktop interface for the Data Detective data-quality engines.

## Requirements

- Python 3.10 or newer
- Windows 10/11 (the project can also run on other platforms supported by PySide6)

## Create a virtual environment (Windows PowerShell)

Run these commands from the project root (the folder containing `desktop/` and `requirements-desktop.txt`):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-desktop.txt
```

If PowerShell blocks activation, use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
```

## Run the application

```powershell
python -m desktop.main
```

## Run tests

```powershell
python -m pytest -q
```

## Project structure

- `desktop/pages/`: user-facing pages and page registry
- `desktop/windows/`: main application window
- `desktop/components/`: reusable tables, sections, metric cards, wheel-safe inputs, and themed dialogs
- `desktop/workers/`: background QThread workers
- `desktop/styles/`: application-wide and page-specific QSS styles
- `desktop/resources/`: project and asset path helpers
- `engines/`: data profiling, issue detection, cleaning, recommendations, and validation logic
- `tests/`: engine tests
- `assets/`: SVG artwork and the multi-resolution Windows application icon

## Notes

- Keep `.venv/`, Python caches, and generated build artifacts out of source control; `.gitignore` already excludes them.
- Data Overview is table/statistics focused; chart sections and Matplotlib/Plotly dependencies have been removed.
- The Data Detective SVG icon is converted to `assets/data_detective_icon.ico` and applied to the application and main window. `desktop/resources/paths.py` supports both normal source execution and PyInstaller's extraction directory.
- Confirmation and error messages use a custom dark-themed dialog instead of native Windows message boxes; this avoids the default Windows message icon and system alert sound.
- The current test suite primarily covers the data engines. GUI behavior and visual appearance must still be checked by launching the application on the target machine.
