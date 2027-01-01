
from io import BytesIO

import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QScrollArea,
    QSizePolicy,
)

from engines.issue_detector import detect_issues
from engines.validator import validate_dataset


from desktop.components.dialogs import show_message
from desktop.components.tables import ScrollableTable

from desktop.components.sections import create_section
from desktop.components.metrics import create_metric_card

from desktop.styles.common import PAGE_CONTENT_MARGINS, PAGE_CONTENT_SPACING
from desktop.styles.pages import REPORTS_STYLE_1


class ReportsPage(QWidget):

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window

        self.original_df = None
        self.cleaned_df = None
        self.issues_before = pd.DataFrame()
        self.issues_after = pd.DataFrame()
        self.validation_results = pd.DataFrame()
        self.quality_score = 0

        self.data_sections = []

        self.setup_ui()
        self.refresh()
        self.setup_style()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.container = QWidget()
        self.container.setObjectName("reportsContainer")

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(*PAGE_CONTENT_MARGINS)
        layout.setSpacing(PAGE_CONTENT_SPACING)

        self.header = QLabel("Reports & Exports")
        self.header.setObjectName("pageTitle")

        self.caption = QLabel(
            "Export your dataset and generate detailed data quality reports."
        )
        self.caption.setWordWrap(True)

        self.warning_label = QLabel(
            "Please upload a dataset from the Home page first."
        )
        self.warning_label.setObjectName("reportsStatus")
        self.warning_label.setWordWrap(True)
        self.warning_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )

        layout.addWidget(
            self.warning_label,
            alignment=Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(self.header)
        layout.addWidget(self.caption)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.summary_frame, self.summary_section = self.create_section(
            "Data Quality Summary"
        )

        self.score_label = QLabel("Data Quality Score: --/100")
        self.score_label.setObjectName("metricValue")
        self.score_label.setWordWrap(True)

        self.score_description = QLabel(
            "Calculated as 70% completeness (non-missing cells) "
            "+ 30% uniqueness (non-duplicate rows). "
            "This is a simplified quality indicator, not a universal standard."
        )
        self.score_description.setWordWrap(True)

        self.summary_section.addWidget(self.score_label)
        self.summary_section.addWidget(self.score_description)

        self.metrics_layout = QHBoxLayout()
        self.metrics_layout.setSpacing(12)

        self.metric_labels = {}

        for key, title in [
            ("original", "Original Rows"),
            ("final", "Final Rows"),
            ("before", "Issues Before"),
            ("after", "Issues After")
        ]:
            card, value_label = create_metric_card(
                title,
                "--",
                title_object_name=None,
                expanding=True,
                wrap_value=True,
            )

            self.metrics_layout.addWidget(card)
            self.metric_labels[key] = value_label

        self.summary_section.addLayout(self.metrics_layout)

        self.validation_frame, self.validation_section = self.create_section(
            "Validation Results"
        )

        self.validation_table = ScrollableTable()
        self.validation_table.setColumnCount(5)
        self.validation_table.setHorizontalHeaderLabels([
            "Column",
            "Rule",
            "Affected Rows",
            "Status",
            "Details"
        ])
        self.validation_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.validation_table.setAlternatingRowColors(True)
        self.validation_table.setWordWrap(True)
        self.validation_table.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        self.validation_table.setMinimumHeight(150)
        self.validation_table.setMaximumHeight(320)
        self.validation_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.validation_empty_label = QLabel(
            "No validation results available yet."
        )
        self.validation_empty_label.setWordWrap(True)

        self.validation_section.addWidget(
            self.validation_empty_label
        )
        self.validation_section.addWidget(
            self.validation_table
        )

        self.report_frame, self.report_section = self.create_section(
            "Data Quality Report"
        )

        report_caption = QLabel(
            "Generate a detailed Excel report containing your data quality analysis."
        )
        report_caption.setWordWrap(True)

        self.download_button = QPushButton(
            "Download Quality Report"
        )
        self.download_button.setMinimumHeight(42)
        self.download_button.clicked.connect(
            self.export_report
        )

        self.report_section.addWidget(report_caption)
        self.report_section.addWidget(self.download_button)

        self.scroll.setWidget(self.container)
        main_layout.addWidget(self.scroll)

        self.set_data_sections_visible(False)
        self.set_dataset_content_visible(False)

    def create_section(self, title):
        section, section_layout = create_section(
            self.container.layout(), title, object_name="contentSection",
            margins=None, expanding=True
        )
        self.data_sections.append(section)
        return section, section_layout

    def set_data_sections_visible(self, visible):
        for section in self.data_sections:
            section.setVisible(visible)

    def set_dataset_content_visible(self, visible):
        self.header.setVisible(visible)
        self.caption.setVisible(visible)

    def calculate_data_quality_score(self, df):
        total_cells = df.shape[0] * df.shape[1]

        if total_cells == 0:
            completeness_ratio = 1.0
        else:
            missing_cells = int(df.isna().sum().sum())
            completeness_ratio = 1 - (
                missing_cells / total_cells
            )

        if len(df) == 0:
            uniqueness_ratio = 1.0
        else:
            duplicate_rows = int(df.duplicated().sum())
            uniqueness_ratio = 1 - (
                duplicate_rows / len(df)
            )

        completeness_ratio = max(
            0.0, min(1.0, completeness_ratio)
        )
        uniqueness_ratio = max(
            0.0, min(1.0, uniqueness_ratio)
        )

        score = 100 * (
            0.7 * completeness_ratio
            + 0.3 * uniqueness_ratio
        )

        return round(score, 1)

    def refresh(self):
        original = getattr(
            self.main_window, "original_df", None
        )

        if (
            original is None
            or original.empty
            or len(original.columns) == 0
        ):
            self.original_df = None
            self.cleaned_df = None

            self.issues_before = pd.DataFrame()
            self.issues_after = pd.DataFrame()
            self.validation_results = pd.DataFrame()
            self.quality_score = 0

            self.warning_label.setText(
                "Please upload a dataset from the Home page first."
            )
            self.warning_label.setVisible(True)

            self.set_dataset_content_visible(False)
            self.set_data_sections_visible(False)

            self.validation_table.setRowCount(0)
            self.validation_table.setVisible(False)
            self.validation_empty_label.setVisible(False)

            return

        self.warning_label.setVisible(False)
        self.set_dataset_content_visible(True)
        self.set_data_sections_visible(True)

        self.original_df = original.copy()

        working = getattr(
            self.main_window, "working_df", None
        )

        if working is None:
            working = getattr(
                self.main_window, "current_df", None
            )

        if working is None:
            working = self.original_df

        self.cleaned_df = working.copy()

        self.prepare_report_data()
        self.update_summary()
        self.update_validation_table()

    def prepare_report_data(self):
        try:
            self.issues_before = detect_issues(
                self.original_df.copy()
            )

            self.issues_after = detect_issues(
                self.cleaned_df.copy()
            )

            if self.issues_before is None:
                self.issues_before = pd.DataFrame()

            if self.issues_after is None:
                self.issues_after = pd.DataFrame()

            results = getattr(
                self.main_window,
                "validation_results",
                None
            )

            if isinstance(results, pd.DataFrame):
                self.validation_results = results.copy()
            else:
                self.validation_results = pd.DataFrame(
                    results if results is not None else []
                )

            rules = getattr(
                self.main_window,
                "validation_rules",
                []
            )

            if self.validation_results.empty and rules:
                self.validation_results = validate_dataset(
                    self.cleaned_df,
                    rules
                )

            self.quality_score = (
                self.calculate_data_quality_score(
                    self.cleaned_df
                )
            )

        except Exception as error:
            show_message(
                self,
                "Report Error",
                f"Could not prepare report data:\n{error}",
                "error",
            )

    def update_summary(self):
        self.score_label.setText(
            f"Data Quality Score: {self.quality_score}/100"
        )

        values = {
            "original": len(self.original_df),
            "final": len(self.cleaned_df),
            "before": len(self.issues_before),
            "after": len(self.issues_after)
        }

        for key, value in values.items():
            self.metric_labels[key].setText(
                f"{value:,}"
            )

    def update_validation_table(self):
        results = self.validation_results

        self.validation_empty_label.setVisible(
            results.empty
        )
        self.validation_table.setVisible(
            not results.empty
        )

        if results.empty:
            self.validation_table.setRowCount(0)
            return

        columns = [
            "Column",
            "Rule",
            "Affected Rows",
            "Status",
            "Details"
        ]

        self.validation_table.setRowCount(len(results))

        for row_index, (_, row) in enumerate(
            results.iterrows()
        ):
            for column_index, column in enumerate(columns):
                value = row.get(column, "")

                item = QTableWidgetItem(
                    str(value) if pd.notna(value) else ""
                )

                item.setFlags(
                    item.flags()
                    & ~Qt.ItemFlag.ItemIsEditable
                )

                self.validation_table.setItem(
                    row_index,
                    column_index,
                    item
                )

        self.validation_table.resizeColumnsToContents()
        self.validation_table.horizontalHeader().setStretchLastSection(
            True
        )

    def create_excel_report(self):
        report_buffer = BytesIO()

        summary = pd.DataFrame({
            "Metric": [
                "Data Quality Score",
                "Original Rows",
                "Final Rows",
                "Issues Before",
                "Issues After"
            ],
            "Value": [
                f"{self.quality_score}/100",
                len(self.original_df),
                len(self.cleaned_df),
                len(self.issues_before),
                len(self.issues_after)
            ]
        })

        with pd.ExcelWriter(
            report_buffer,
            engine="openpyxl"
        ) as writer:

            summary.to_excel(
                writer,
                sheet_name="Data Quality Summary",
                index=False
            )

            self.validation_results.to_excel(
                writer,
                sheet_name="Validation Results",
                index=False
            )

        return report_buffer.getvalue()

    def export_report(self):
        if self.original_df is None:
            show_message(
                self,
                "No Dataset",
                "Please upload a dataset first.",
                "warning",
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Data Quality Report",
            "data_quality_report.xlsx",
            "Excel Files (*.xlsx)"
        )

        if not file_path:
            return

        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            report_data = self.create_excel_report()

            with open(file_path, "wb") as file:
                file.write(report_data)

            show_message(
                self,
                "Export Successful",
                "Data Quality Report exported successfully.",
                "success",
            )

        except Exception as error:
            show_message(
                self,
                "Export Error",
                f"Could not export report:\n{error}",
                "error",
            )

    def setup_style(self):
        self.setStyleSheet(REPORTS_STYLE_1)
