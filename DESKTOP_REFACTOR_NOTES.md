# Data Detective Desktop refactoring notes

## Completed in this pass

- Extracted the four `QThread` workers into `desktop/workers/` without changing
  their processing logic or signal names.
- Added shared table classes and a reusable DataFrame-to-table population helper
  in `desktop/components/tables.py`.
- Updated Overview, Issue Detection, and Cleaning to delegate their existing
  `fill_table` methods to the shared helper while retaining their page-specific
  row-height and minimum-height behavior.
- Added a shared section factory in `desktop/components/sections.py` and moved
  the repeated section construction from Overview, Issue Detection, Cleaning,
  Validation, and Reports into it. Each page still controls its own object name,
  margins, tracking, and return contract.
- Added desktop dependencies through `requirements-desktop.txt`.
- Added `.gitignore` rules for Python caches, virtual environments, and build
  artifacts. Removed cached bytecode from the delivered archive.

## Intentionally not changed

- Page-specific table configuration remains in each page because the pages use
  different header sizing, scrollbar, and height policies.
- Page-specific styles remain in the page modules. Moving them without running
  the Qt application and comparing screenshots could change the appearance.
- SVG files remain in the top-level `assets/` directory because the current
  application does not yet use a centralized resource-path mechanism.
- Engine algorithms and page workflows were not rewritten.

## Verification

- `python -m compileall -q desktop engines tests` passed.
- `python -m pytest -q --ignore=tests/test_validator.py`: 12 passed.
- The Validator test could not be collected in the available environment because
  `pandera` is not installed there. Install dependencies with
  `pip install -r requirements-desktop.txt` and run `python -m pytest -q`.
- PySide6 is not installed in the available verification environment, so a live
  GUI launch and visual regression check were not possible.

## Additional refactoring pass

- Added `desktop/components/metrics.py` and migrated the repeated metric-card
  construction in Data Overview, Reports, and Validation. Existing margins,
  spacing, sizing policies, wrapping, object names, and displayed values are
  retained through optional helper arguments.
- Extracted all nine static `setStyleSheet()` strings from the six page modules
  into `desktop/styles/pages.py`. The stylesheet text itself was preserved;
  each page now imports its named constants rather than embedding large QSS
  blocks in the widget class.
- Added `desktop/resources/paths.py` with stable project/assets path helpers.
  Existing SVG files remain in the same `assets/` directory, so current paths
  and packaging are not disrupted. No visual assets were moved because the
  current UI does not yet reference them directly.
- Updated package exports for shared components and resource helpers.

## Verification after the additional pass

- Python syntax compilation and the engine test suite were rerun after these
  changes; see the delivered verification report for exact results.
- The application should be launched and visually checked again on Windows,
  because this environment cannot confirm Qt rendering or compare screenshots.

- Verification detail for this pass: `python -m compileall -q desktop engines tests`
  passed, and `python -m pytest -q --ignore=tests/test_validator.py` passed
  (12 tests). The full `python -m pytest -q` collection is still blocked in
  this clean verification environment because `pandera` is not installed;
  `requirements.txt` already lists `pandera`, so install the desktop
  requirements in the project's `.venv` before rerunning the full suite.


## Fix 3 – issue detection and shared visual defaults
- Fixed the missing `fill_dataframe_table` import in Issue Detection.
- Issue Detection now uses the shared `WheelPassthroughTable` implementation.
- Moved the existing Main Window stylesheet verbatim into `desktop/styles/common.py`.
- Centralized shared data-page content margins and spacing in `PAGE_CONTENT_MARGINS` and `PAGE_CONTENT_SPACING`; Home keeps its bespoke dashboard layout.
- Validation content margins now align with the other data pages. Page-specific controls, cards, and functional layouts remain page-specific.

## Fix 4 – page registry and import cleanup

- Added `desktop/pages/registry.py` as the single source of truth for page names
  and page classes. Navigation buttons and stacked-page construction now use
  the same registry, removing the duplicated page-name list and conditional
  page-construction chain from `MainWindow`.
- Kept the existing page order and labels unchanged: Dashboard, Data Overview,
  Issue Detection, Data Cleaning, Validation, Reports.
- Removed unused imports from Data Overview, Data Cleaning, Issue Detection,
  Reports, and Validation. Public re-exports in package `__init__.py` files
  were intentionally retained.
- Did not move or activate SVG assets: no current page references those assets,
  and changing the UI's icon/logo behavior without a visual check would exceed
  a safe refactoring-only change.
- Did not change dataset loading, navigation behavior, page refresh behavior,
  worker logic, or any engine algorithms.

## Verification after Fix 4

- `python -m compileall -q desktop engines tests` passed.
- `python -m pytest -q --ignore=tests/test_validator.py` passed: 12 tests.
- The complete suite and live Qt GUI still require verification in the user's
  `.venv` with the desktop dependencies installed. This environment does not
  have PySide6 or pandera installed.

## Final consolidation pass

- Added `README_DESKTOP.md` with clean Windows virtual-environment setup, dependency installation, launch, and test commands.
- Added `DESKTOP_RELEASE_CHECKLIST.md` with automated checks and a page-by-page manual regression checklist for the user's final local test.
- Performed a final static import-use scan across the `desktop/` Python modules; no unused imports were identified by the scan.
- Rechecked the shared page layout defaults. The five data pages use the shared content margins and spacing; Home retains its distinct dashboard layout intentionally.
- Kept SVG files in `assets/` and did not add speculative UI references because the current pages do not consume them. Resource path helpers remain available for future integration.
- No page workflow, engine algorithm, worker signal, page order, stylesheet text, or visual asset was intentionally changed in this consolidation pass.

## Final consolidation verification in the available build environment

- `python -m compileall -q desktop engines tests`: passed.
- `python -m pytest -q --ignore=tests/test_validator.py`: 12 passed.
- `python -m pytest -q`: could not collect `tests/test_validator.py` because `pandera` is absent from this build environment. `requirements.txt` includes `pandera`; install `requirements-desktop.txt` in the user's `.venv` and rerun the full suite.
- PySide6 is absent from this build environment, so live GUI and visual regression checks remain for the user's Windows machine. See `DESKTOP_RELEASE_CHECKLIST.md`.


## Final UI correction pass

- Fixed Validation's rule-type selector remaining disabled after the initial no-dataset state; it is re-enabled when a dataset is available.
- Added shared wheel-safe combo boxes and a wheel-safe numeric spin box so scrolling a page does not alter selected values.
- Removed all chart widgets, chart sections, chart-rendering methods, and Matplotlib/Plotly dependencies. Data Overview retains summary metrics, preview, column profile, numeric/categorical/datetime statistics, outlier analysis, and Excel export.
- Removed the Dashboard's Explore Data Detective navigation cards and moved Upload Dataset directly below the welcome text.
- Added the requested About the Developer content and external profile links to the bottom of the sidebar.
- Moved the Reports no-dataset notice to the same first-content position used by the other data pages.
- Scoped Data Cleaning background styling and aligned its combo-box popup and focus colors with the existing dark/blue palette.
- Styled the Data Overview table corner/header filler to match the dark table header and disabled the corner select-all control.
- GUI rendering remains to be visually verified on Windows.


## Final pre-packaging UI polish

- Converted `assets/data_detective_icon.svg` into a multi-resolution `assets/data_detective_icon.ico` and applied it at both QApplication and main-window level for title-bar and taskbar identity.
- Added PyInstaller-aware asset lookup through `sys._MEIPASS` so the packaged application can locate its icon and other assets.
- Replaced native QMessageBox notifications throughout the desktop UI with a shared dark-themed, silent dialog using Data Detective success, warning, error, and information states.
- Enabled styled section backgrounds and aligned Data Cleaning and Validation cards with the filled dark card treatment used by Reports.
- Removed Validation's broad transparent QWidget selector so it no longer overrides child section backgrounds.
- Styled the Data Overview header filler and stretched the Column Profile's final column to remove the unused gray/brown header area.
- No engine logic, data transformations, worker behavior, or page workflows were changed.
- PySide6 is not installed in this build environment, so final visual rendering and the actual Windows taskbar icon must be checked on the user's machine before creating the executable.

## Final Pre-Packaging UI Polish (January 2027)

- Data Cleaning section cards now use the same `contentSection` surface treatment as the Data Quality Summary cards, with explicit styled-background handling.
- Dashboard hero and current-dataset content are horizontally centered in a constrained content area.
- Sidebar branding uses the project SVG app icon instead of the magnifying-glass emoji.
- Issue Detection and Cleaning Recommendations display styled empty-state messages instead of blank tables when their result sets are empty.


## Final UI polish before packaging

- Renamed the navigable Dashboard page to Home.
- Removed the fixed hero minimum height and added vertical breathing room and a minimum upload-button height to prevent clipping.
- Flattened Data Cleaning operation checkboxes with transparent backgrounds, subtle bottom dividers, and a restrained hover state.
