"""Shared application-wide styles and page layout defaults."""

PAGE_CONTENT_MARGINS = (12, 12, 12, 24)
PAGE_CONTENT_SPACING = 18

MAIN_WINDOW_STYLE = r"""
            QMainWindow {
                background-color: #111827;
            }

            QWidget {
                color: #FFFFFF;
                font-family: Segoe UI;
                font-size: 13px;
            }

            QFrame#sidebar {
                background-color: #1F2937;
                border-right: 1px solid #374151;
            }

            QLabel#logo {
                font-size: 21px;
                font-weight: bold;
            }

            QLabel#pageTitle {
                font-size: 27px;
                font-weight: bold;
            }

            QLabel#fileLabel {
                color: #D1D5DB;
                font-size: 13px;
            }

            QLabel#datasetInfo {
                color: #9CA3AF;
                font-size: 12px;
            }

            QLabel#aboutTitle {
                color: #F9FAFB;
                font-size: 11px;
                font-weight: 700;
                padding-top: 10px;
                border-top: 1px solid #374151;
            }

            QLabel#aboutDeveloperLine {
                color: #F3F4F6;
                font-size: 10px;
                font-weight: 600;
            }

            QLabel#aboutSecondaryLine,
            QLabel#aboutLegal {
                color: #D1D5DB;
                font-size: 9px;
            }

            QLabel#aboutLinks {
                color: #D1D5DB;
                font-size: 9px;
            }

            QLabel#aboutCopyright {
                color: #9CA3AF;
                font-size: 8px;
            }

            QLabel#aboutLinks a {
                color: #60A5FA;
                text-decoration: none;
            }

            QLabel#placeholder {
                color: #9CA3AF;
                font-size: 16px;
            }

            QPushButton#navButton {
                background-color: transparent;
                color: #D1D5DB;
                border: none;
                text-align: left;
                padding: 12px;
                border-radius: 7px;
            }

            QPushButton#navButton:hover {
                background-color: #374151;
            }

            QPushButton#navButton[active="true"] {
                background-color: #2563EB;
                color: white;
                font-weight: bold;
            }

            QPushButton#uploadButton {
                background-color: #2563EB;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 12px 18px;
                font-weight: bold;
            }

            QPushButton#uploadButton:hover {
                background-color: #1D4ED8;
            }
"""
