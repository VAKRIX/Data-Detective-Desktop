
import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QFileDialog,
    QProgressBar,
    QHeaderView,
    QGridLayout,
    QAbstractItemView,
)


from desktop.components.dialogs import show_message

from desktop.workers.profile_worker import ProfileWorker

from desktop.components.tables import DataTable, fill_dataframe_table
from desktop.components.inputs import WheelPassthroughComboBox

from desktop.components.sections import create_section
from desktop.components.metrics import create_metric_card

from desktop.styles.common import PAGE_CONTENT_MARGINS, PAGE_CONTENT_SPACING
from desktop.styles.pages import DATA_OVERVIEW_STYLE_1, DATA_OVERVIEW_STYLE_2, DATA_OVERVIEW_STYLE_3


class DataOverviewPage(QWidget):

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window

        self.df = None
        self.profile = None
        self.column_profile = None
        self.numeric_profile = None
        self.categorical_profile = None
        self.datetime_profile = None

        self.date_format = "US"
        self.profile_version = 0
        self.workers = []

        self.data_sections = []

        self.setup_ui()
        self.apply_style()

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("overviewScrollArea")
        self.scroll.setWidgetResizable(True)

        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.container = QWidget()
        self.container.setObjectName("overviewContainer")
        self.container.setAutoFillBackground(True)

        self.container.setStyleSheet(DATA_OVERVIEW_STYLE_1)

        self.content = QVBoxLayout(self.container)
        self.content.setContentsMargins(*PAGE_CONTENT_MARGINS)
        self.content.setSpacing(PAGE_CONTENT_SPACING)

        self.status_label = QLabel(
            "Please upload a dataset from the Home page first."
        )
        self.status_label.setObjectName("overviewStatus")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )

        self.status_label.setStyleSheet(DATA_OVERVIEW_STYLE_2)

        self.content.addWidget(self.status_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setMaximumHeight(5)
        self.progress.hide()
        self.content.addWidget(self.progress)

        self.setup_summary()
        self.setup_preview()
        self.setup_column_profile()
        self.setup_numeric_statistics()
        self.setup_outlier_analysis()
        self.setup_categorical_statistics()
        self.setup_datetime_statistics()

        self.export_container = QWidget()
        export_layout = QHBoxLayout(self.export_container)
        export_layout.setContentsMargins(0, 0, 0, 0)
        export_layout.addStretch()

        self.export_button = QPushButton("Export Excel Report")
        self.export_button.setObjectName("exportButton")
        self.export_button.clicked.connect(self.export_report)

        export_layout.addWidget(self.export_button)
        self.content.addWidget(self.export_container)

        self.content.addStretch()

        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll)

        self.set_data_sections_visible(False)

    def set_data_sections_visible(self, visible):
        for section in self.data_sections:
            section.setVisible(visible)

        self.export_container.setVisible(visible)

    def create_section(self, title, description=None):
        section, layout = create_section(
            self.content, title, description,
            object_name="overviewCard", margins=(18, 18, 18, 18), expanding=False
        )
        self.data_sections.append(section)
        return layout

    def create_table(self, layout):
        table = DataTable()

        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        table.setAlternatingRowColors(True)
        table.setCornerButtonEnabled(False)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setTextElideMode(Qt.TextElideMode.ElideNone)

        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(36)

        header = table.horizontalHeader()
        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        header.setMinimumSectionSize(110)
        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft |
            Qt.AlignmentFlag.AlignVCenter
        )

        table.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        table.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        table.setMinimumHeight(110)
        table.setSizeAdjustPolicy(
            QAbstractItemView.SizeAdjustPolicy.AdjustToContents
        )

        layout.addWidget(table)

        return table

    def setup_summary(self):
        layout = self.create_section(
            "Dataset Summary",
            "A quick overview of your dataset."
        )

        self.summary_grid = QGridLayout()
        self.summary_grid.setSpacing(12)
        layout.addLayout(self.summary_grid)

        self.summary_cards = {}

        metrics = [
            ("rows", "Total Rows", "0"),
            ("columns", "Total Columns", "0"),
            ("duplicates", "Duplicate Rows", "0"),
            ("missing", "Missing Values", "0"),
            ("memory", "Memory Usage", "0 KB"),
        ]

        for index, (key, title, value) in enumerate(metrics):
            card, value_label = create_metric_card(
                title,
                value,
                margins=(14, 14, 14, 14),
                spacing=8,
            )

            self.summary_grid.addWidget(card, 0, index)
            self.summary_cards[key] = value_label

    def setup_preview(self):
        layout = self.create_section(
            "Data Preview",
            "The first 10 rows of your dataset."
        )

        self.preview_table = self.create_table(layout)

    def setup_column_profile(self):
        layout = self.create_section(
            "Column Profile",
            "Data types, missing values, missing percentages, "
            "and unique values for every column."
        )

        self.column_table = self.create_table(layout)
        self.column_table.horizontalHeader().setStretchLastSection(True)

    def setup_numeric_statistics(self):
        layout = self.create_section(
            "Numeric Statistics",
            "Statistical summary of all numeric columns."
        )
        self.numeric_table = self.create_table(layout)

    def setup_outlier_analysis(self):
        layout = self.create_section(
            "IQR & Outlier Analysis",
            "Outliers are identified using the 1.5 × IQR method. "
            "This analysis does not modify your dataset."
        )

        self.outlier_table = self.create_table(layout)

    def setup_categorical_statistics(self):
        layout = self.create_section(
            "Categorical Statistics",
            "Frequency and most frequent values for categorical columns."
        )
        self.categorical_table = self.create_table(layout)

    def setup_datetime_statistics(self):
        layout = self.create_section(
            "Datetime Statistics",
            "Date ranges, unique dates, and most frequent dates."
        )

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Date Format"))

        self.date_format_combo = WheelPassthroughComboBox()
        self.date_format_combo.addItems([
            "US (MM/DD/YYYY)",
            "UK (DD/MM/YYYY)"
        ])

        self.date_format_combo.currentTextChanged.connect(
            self.change_date_format
        )

        controls.addWidget(self.date_format_combo)
        controls.addStretch()

        layout.addLayout(controls)

        self.datetime_table = self.create_table(layout)

    def apply_style(self):
        self.setStyleSheet(DATA_OVERVIEW_STYLE_3)

    def refresh(self):
        self.df = self.main_window.current_df

        if self.df is None or self.df.empty:
            self.clear_data()
            self.status_label.setText(
                "Please upload a dataset from the Home page first."
            )
            return

        self.set_data_sections_visible(True)

        self.update_summary()
        self.update_preview()
        self.start_profiling()

    def clear_data(self):
        self.profile_version += 1

        self.profile = None
        self.column_profile = None
        self.numeric_profile = None
        self.categorical_profile = None
        self.datetime_profile = None

        self.set_data_sections_visible(False)

        for table in [
            self.preview_table,
            self.column_table,
            self.numeric_table,
            self.outlier_table,
            self.categorical_table,
            self.datetime_table,
        ]:
            table.clear()
            table.setRowCount(0)
            table.setColumnCount(0)

        for label in self.summary_cards.values():
            label.setText("0")

        self.summary_cards["memory"].setText("0 KB")

        self.progress.hide()

    def start_profiling(self):
        if self.df is None or self.df.empty:
            return

        self.profile_version += 1
        version = self.profile_version

        self.progress.show()
        self.status_label.setText(
            "Analyzing dataset... Please wait."
        )

        worker = ProfileWorker(
            self.df.copy(deep=True),
            self.date_format
        )

        self.workers.append(worker)

        worker.finished_profile.connect(
            lambda result, v=version:
            self.on_profile_finished(result, v)
        )

        worker.failed.connect(
            lambda error, v=version:
            self.on_profile_failed(error, v)
        )

        worker.finished.connect(
            lambda w=worker: self.cleanup_worker(w)
        )

        worker.start()

    def cleanup_worker(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)

        worker.deleteLater()

    def on_profile_finished(self, result, version):
        if version != self.profile_version:
            return

        if not isinstance(result, tuple) or len(result) != 5:
            self.on_profile_failed(
                "The profiling engine returned an invalid result.",
                version
            )
            return

        (
            self.profile,
            self.column_profile,
            self.numeric_profile,
            self.categorical_profile,
            self.datetime_profile,
        ) = result

        self.progress.hide()

        self.status_label.setText(
            "Dataset analysis completed successfully."
        )

        self.update_profile_tables()

    def on_profile_failed(self, error, version):
        if version != self.profile_version:
            return

        self.progress.hide()

        self.status_label.setText(
            f"Analysis failed: {error}"
        )

        show_message(
            self,
            "Profiling Error",
            error,
            "error",
        )

    def fill_table(self, table, dataframe):
        fill_dataframe_table(table, dataframe, min_height=110, row_height=36, empty_if_none=False)

    def update_summary(self):
        memory_kb = self.df.memory_usage(
            deep=True
        ).sum() / 1024

        values = {
            "rows": f"{len(self.df):,}",
            "columns": f"{len(self.df.columns):,}",
            "duplicates": f"{self.df.duplicated().sum():,}",
            "missing": f"{self.df.isna().sum().sum():,}",
            "memory": f"{memory_kb:,.2f} KB",
        }

        for key, value in values.items():
            self.summary_cards[key].setText(value)

    def update_preview(self):
        self.fill_table(
            self.preview_table,
            self.df.head(10)
        )

    def update_profile_tables(self):
        self.fill_table(self.column_table, self.column_profile)
        self.fill_table(self.numeric_table, self.numeric_profile)
        self.fill_table(self.outlier_table, self.get_outlier_table())
        self.fill_table(self.categorical_table, self.categorical_profile)
        self.fill_table(self.datetime_table, self.datetime_profile)

    def get_outlier_table(self):
        if self.numeric_profile is None:
            return pd.DataFrame()

        columns = [
            "Column",
            "Q1",
            "Q3",
            "IQR",
            "Lower Bound",
            "Upper Bound",
            "Outlier Count",
            "Outlier %",
            "Outlier Values",
        ]

        available = [
            column for column in columns
            if column in self.numeric_profile.columns
        ]

        return self.numeric_profile[available].copy()

    def change_date_format(self, selected_format):
        self.date_format = (
            "US" if selected_format.startswith("US") else "UK"
        )

        if self.df is not None and not self.df.empty:
            self.start_profiling()

    def export_report(self):
        if self.profile is None:
            show_message(
                self,
                "No Data",
                "Please wait until profiling is complete.",
                "warning",
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Data Overview",
            "data_overview.xlsx",
            "Excel Files (*.xlsx)"
        )

        if not file_path:
            return

        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            with pd.ExcelWriter(
                file_path,
                engine="openpyxl"
            ) as writer:

                summary_data = [
                    ["Total Rows", self.profile["total_rows"]],
                    ["Total Columns", self.profile["total_columns"]],
                    ["Duplicate Rows", self.profile["duplicate_rows"]],
                    ["Memory Usage (KB)", self.profile["memory_usage"]],
                ]

                pd.DataFrame(
                    summary_data,
                    columns=["Metric", "Value"]
                ).to_excel(
                    writer,
                    sheet_name="Dataset Summary",
                    index=False
                )

                export_data = [
                    ("Column Profile", self.column_profile),
                    ("Numeric Statistics", self.numeric_profile),
                    ("Categorical Statistics", self.categorical_profile),
                    ("Datetime Statistics", self.datetime_profile),
                ]

                for sheet_name, dataframe in export_data:
                    if not isinstance(dataframe, pd.DataFrame):
                        dataframe = pd.DataFrame()

                    export_df = dataframe.copy()

                    if "Outlier Values" in export_df.columns:
                        export_df["Outlier Values"] = (
                            export_df["Outlier Values"].apply(
                                self.format_excel_value
                            )
                        )

                    export_df.to_excel(
                        writer,
                        sheet_name=sheet_name,
                        index=False
                    )

            show_message(
                self,
                "Export Complete",
                "Data Overview exported successfully.",
                "success",
            )

        except Exception as error:
            show_message(
                self,
                "Export Error",
                str(error),
                "error",
            )

    @staticmethod
    def format_excel_value(value):
        if isinstance(value, (list, tuple, set)):
            return ", ".join(map(str, value))

        try:
            if pd.isna(value):
                return ""
        except (TypeError, ValueError):
            pass

        return str(value)
