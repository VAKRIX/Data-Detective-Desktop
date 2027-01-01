# Desktop release and manual verification checklist

Use this checklist after extracting the final archive and installing `requirements-desktop.txt` in a clean virtual environment.

## Automated checks

- [ ] `python -m compileall -q desktop engines tests`
- [ ] `python -m pytest -q`
- [ ] `python -m desktop.main` launches without a traceback

## GUI regression checks

- [ ] Home opens, shows the upload button below the welcome text, and reflects the current dataset state.
- [ ] About the Developer appears at the bottom of the left navigation with working LinkedIn and GitHub links.
- [ ] Data Overview loads profile metrics and tables (charts have been removed).
- [ ] Issue Detection runs its worker and displays issues/recommendations.
- [ ] Data Cleaning runs selected operations and updates the resulting dataset.
- [ ] Validation allows all rule types to be selected, configured, and run.
- [ ] Scrolling over dropdowns and numeric inputs does not change their values.
- [ ] Reports generates and exports the expected report.
- [ ] Navigation works across all six pages.
- [ ] Uploading a CSV works, including UTF-8 and CP1256 encoded files.
- [ ] Uploading an XLSX file works and uses the first worksheet by default.
- [ ] Uploading a second dataset resets dataset-dependent validation/cleaning state as expected.
- [ ] No page has unexpected horizontal overflow, clipped controls, or broken scroll behavior.
- [ ] Shared data-page content margins and the no-dataset notice position look consistent.
- [ ] Application and taskbar use the Data Detective icon from `assets/data_detective_icon.ico`.
- [ ] Dataset-loaded and export confirmations use the custom silent dark-themed dialog.
- [ ] Data Overview Column Profile header filler and final column use the dark table-header color.
- [ ] Data Cleaning and Validation section cards use the same filled card treatment as Reports.
- [ ] Data Cleaning dropdowns and buttons use the shared dark/blue palette.
- [ ] No chart sections or chart-library dependencies remain.
- [ ] Existing page-specific colors, cards, tables, and controls remain visually unchanged.

## Known verification limits of this archive build

- The available build environment did not have PySide6 installed, so a live GUI launch and screenshot comparison were not possible here.
- The available build environment did not have `pandera` installed, so `tests/test_validator.py` could not be collected there. Install all requirements and rerun the full test suite on the target machine.
- The SVG icon is converted to a multi-resolution Windows `.ico` and applied to the app and main window. Live rendering still needs confirmation on Windows.

## Final UI Polish
- [x] Align Data Cleaning section cards with the Data Quality Summary surface style.
- [x] Center Home content.
- [x] Replace sidebar emoji branding with the application SVG icon.
- [x] Show empty-state messages instead of blank issue/recommendation tables.
- [ ] Run the full Windows GUI regression test before PyInstaller packaging.
