
from pathlib import Path

import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QFileDialog,
    QStackedWidget,
)

from desktop.pages.registry import PAGE_NAMES, PAGE_REGISTRY
from desktop.styles.common import MAIN_WINDOW_STYLE
from desktop.components.dialogs import show_message
from desktop.resources.paths import asset_path
from PySide6.QtGui import QIcon, QPixmap


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.original_df = None
        self.current_df = None
        self.working_df = None
        self.current_file = None
        self.excel_sheets = {}
        self.active_sheet_name = None

        self.validation_rules = []
        self.validation_results = []

        self.cleaning_revision = 0
        self.last_cleaning_result = None

        self.pages = {}
        self.nav_buttons = {}
        self.loaded_pages = set()

        self.setWindowTitle("Data Detective")
        self.setWindowIcon(QIcon(str(asset_path("data_detective_icon.ico"))))
        self.resize(1200, 750)
        self.setMinimumSize(1000, 650)

        self.setup_ui()
        self.setup_style()

        self.change_page("Home")

    def setup_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(320)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(20, 30, 20, 26)
        sidebar_layout.setSpacing(8)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(10)

        logo_icon = QLabel()
        logo_icon.setFixedSize(30, 30)
        logo_icon.setPixmap(
            QIcon(str(asset_path("data_detective_icon.svg"))).pixmap(30, 30)
        )
        logo_icon.setScaledContents(True)

        logo = QLabel("Data Detective")
        logo.setObjectName("logo")

        logo_row.addWidget(logo_icon)
        logo_row.addWidget(logo)
        logo_row.addStretch()
        sidebar_layout.addLayout(logo_row)

        sidebar_layout.addSpacing(30)

        for page_name in PAGE_NAMES:

            button = QPushButton(page_name)
            button.setObjectName("navButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, name=page_name:
                self.change_page(name)
            )

            sidebar_layout.addWidget(button)
            self.nav_buttons[page_name] = button

        sidebar_layout.addStretch()

        about_title = QLabel("About the Developer")
        about_title.setObjectName("aboutTitle")
        sidebar_layout.addWidget(about_title)

        developer_name = QLabel("Mohamed Ahmed Medany")
        developer_name.setObjectName("aboutDeveloperLine")
        developer_name.setWordWrap(False)
        sidebar_layout.addWidget(developer_name)

        developer_role = QLabel("Developer of Data Detective.")
        developer_role.setObjectName("aboutSecondaryLine")
        developer_role.setWordWrap(False)
        sidebar_layout.addWidget(developer_role)

        connect_links = QLabel(
            'Connect with me: '
            '<a href="https://www.linkedin.com/in/-mohamed-medany/">LinkedIn</a>'
            ' &nbsp;|&nbsp; '
            '<a href="https://github.com/VAKRIX">GitHub</a>'
        )
        connect_links.setObjectName("aboutLinks")
        connect_links.setTextFormat(Qt.TextFormat.RichText)
        connect_links.setOpenExternalLinks(True)
        connect_links.setWordWrap(False)
        sidebar_layout.addWidget(connect_links)

        proprietary_title = QLabel("Proprietary Software")
        proprietary_title.setObjectName("aboutTitle")
        sidebar_layout.addSpacing(8)
        sidebar_layout.addWidget(proprietary_title)

        proprietary_notice = QLabel(
            "Data Detective is proprietary software. Its source code, original "
            "design, and materials may not be copied, modified, or redistributed "
            "without prior written permission, except where permitted by applicable law."
        )
        proprietary_notice.setObjectName("aboutLegal")
        proprietary_notice.setWordWrap(True)
        sidebar_layout.addWidget(proprietary_notice)

        copyright_line = QLabel(
            "© 2026 Mohamed Ahmed Medany. All Rights Reserved."
        )
        copyright_line.setObjectName("aboutCopyright")
        copyright_line.setWordWrap(False)
        sidebar_layout.addSpacing(8)
        sidebar_layout.addWidget(copyright_line)
        sidebar_layout.addSpacing(4)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(35, 30, 35, 30)
        content_layout.setSpacing(15)

        header_layout = QHBoxLayout()

        self.content_title = QLabel("Home")
        self.content_title.setObjectName("pageTitle")

        header_layout.addWidget(self.content_title)
        header_layout.addStretch()

        self.file_label = QLabel("No dataset uploaded")
        self.file_label.setObjectName("fileLabel")

        self.dataset_info = QLabel("")
        self.dataset_info.setObjectName("datasetInfo")

        self.stacked_widget = QStackedWidget()

        content_layout.addLayout(header_layout)
        content_layout.addWidget(self.file_label)
        content_layout.addWidget(self.dataset_info)
        content_layout.addSpacing(10)
        content_layout.addWidget(self.stacked_widget)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(content)

        for page_name, page_class in PAGE_REGISTRY.items():
            page = page_class(self)
            self.pages[page_name] = page
            self.stacked_widget.addWidget(page)

    def change_page(self, page_name):

        if page_name not in self.pages:
            return

        page = self.pages[page_name]

        self.stacked_widget.setCurrentWidget(page)
        self.content_title.setText(page_name)

        if page_name not in self.loaded_pages:

            if hasattr(page, "refresh"):
                page.refresh()

            self.loaded_pages.add(page_name)

        for name, button in self.nav_buttons.items():
            button.setProperty("active", name == page_name)
            button.style().unpolish(button)
            button.style().polish(button)

    def refresh_all_pages(self):

        self.loaded_pages.clear()

        current_page = self.stacked_widget.currentWidget()

        if hasattr(current_page, "refresh"):
            current_page.refresh()

        current_name = next(
            (
                name for name, page in self.pages.items()
                if page is current_page
            ),
            None
        )

        if current_name:
            self.loaded_pages.add(current_name)

    def upload_dataset(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Dataset",
            "",
            "Data Files (*.csv *.xlsx)"
        )

        if not file_path:
            return

        try:

            extension = Path(file_path).suffix.lower()

            if extension == ".csv":

                try:
                    df = pd.read_csv(
                        file_path,
                        encoding="utf-8-sig"
                    )
                except UnicodeDecodeError:
                    df = pd.read_csv(
                        file_path,
                        encoding="cp1256"
                    )

                self.excel_sheets = {}
                self.active_sheet_name = None

            elif extension == ".xlsx":

                self.excel_sheets = pd.read_excel(
                    file_path,
                    sheet_name=None
                )

                if not self.excel_sheets:
                    raise ValueError(
                        "The Excel file contains no sheets."
                    )

                self.active_sheet_name = next(
                    iter(self.excel_sheets)
                )

                df = self.excel_sheets[
                    self.active_sheet_name
                ].copy()

            else:
                raise ValueError("Unsupported file format.")

            if df.empty or len(df.columns) == 0:
                raise ValueError("The dataset is empty.")

            if any(
                str(column).strip() == ""
                for column in df.columns
            ):
                raise ValueError(
                    "The dataset contains empty column names."
                )

            self.original_df = df.copy(deep=True)
            self.current_df = df.copy(deep=True)
            self.working_df = df.copy(deep=True)
            self.current_file = file_path

            self.validation_rules.clear()
            self.validation_results.clear()

            self.cleaning_revision = 0
            self.last_cleaning_result = None

            self.file_label.setText(
                f"Loaded: {Path(file_path).name}"
            )

            self.dataset_info.setText(
                f"Rows: {len(df):,}  |  "
                f"Columns: {len(df.columns):,}"
            )

            self.refresh_all_pages()

            show_message(
                self,
                "Dataset Loaded",
                "Your dataset was loaded successfully.",
                "success",
            )

        except Exception as error:

            show_message(
                self,
                "Dataset Loading Error",
                str(error),
                "error",
            )

    def setup_style(self):

        self.setStyleSheet(MAIN_WINDOW_STYLE)
