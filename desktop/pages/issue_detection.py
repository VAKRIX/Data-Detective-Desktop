
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QScrollArea,
    QProgressBar,
    QHeaderView,
    QAbstractItemView,
)


from desktop.workers.issue_detection_worker import IssueDetectionWorker

from desktop.components.sections import create_section
from desktop.components.tables import WheelPassthroughTable, fill_dataframe_table

from desktop.styles.common import PAGE_CONTENT_MARGINS, PAGE_CONTENT_SPACING
from desktop.styles.pages import ISSUE_DETECTION_STYLE_1, ISSUE_DETECTION_STYLE_2, ISSUE_EMPTY_STATE_STYLE


class IssueDetectionPage(QWidget):

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window

        self.df = None
        self.issues = None
        self.recommendations = None

        self.analysis_version = 0
        self.workers = []

        self.data_sections = []

        self.setup_ui()
        self.apply_style()

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("issueScrollArea")
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.container = QWidget()
        self.container.setObjectName("issueContainer")
        self.container.setAutoFillBackground(True)

        self.content = QVBoxLayout(self.container)
        self.content.setContentsMargins(*PAGE_CONTENT_MARGINS)
        self.content.setSpacing(PAGE_CONTENT_SPACING)

        self.status_label = QLabel(
            "Please upload a dataset from the Home page first."
        )
        self.status_label.setObjectName("issueStatus")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )

        self.content.addWidget(self.status_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setMaximumHeight(5)
        self.progress.hide()

        self.content.addWidget(self.progress)

        self.setup_detected_issues()
        self.setup_recommendations()

        self.content.addStretch()

        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll)

        self.set_data_sections_visible(False)

    def set_data_sections_visible(self, visible):
        for section in self.data_sections:
            section.setVisible(visible)

    def create_section(self, title, description=None):
        section, layout = create_section(
            self.content, title, description,
            object_name="issueCard", margins=(18, 18, 18, 18), expanding=False
        )
        self.data_sections.append(section)
        return layout

    def create_table(self, layout):
        table = WheelPassthroughTable()

        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setTextElideMode(
            Qt.TextElideMode.ElideNone
        )

        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(40)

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

        layout.addWidget(table)

        return table

    def setup_detected_issues(self):
        layout = self.create_section(
            "Detected Issues",
            "Identify data quality problems found in your dataset."
        )

        self.issues_summary = QLabel(
            "No analysis has been performed yet."
        )
        self.issues_summary.setObjectName("resultSummary")
        layout.addWidget(self.issues_summary)

        self.issues_empty_state = QLabel("No data quality issues detected. Your dataset looks good.")
        self.issues_empty_state.setObjectName("emptyState")
        self.issues_empty_state.setWordWrap(True)
        self.issues_empty_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.issues_empty_state.hide()
        layout.addWidget(self.issues_empty_state)

        self.issues_table = self.create_table(layout)

    def setup_recommendations(self):
        layout = self.create_section(
            "Cleaning Recommendations",
            "Recommended actions based on detected data quality patterns."
        )

        self.recommendations_summary = QLabel(
            "No recommendations available yet."
        )
        self.recommendations_summary.setObjectName("resultSummary")
        layout.addWidget(self.recommendations_summary)

        self.recommendations_empty_state = QLabel("No cleaning recommendations are needed right now.")
        self.recommendations_empty_state.setObjectName("emptyState")
        self.recommendations_empty_state.setWordWrap(True)
        self.recommendations_empty_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.recommendations_empty_state.hide()
        layout.addWidget(self.recommendations_empty_state)

        self.recommendations_table = self.create_table(layout)

    def apply_style(self):
        self.container.setStyleSheet(ISSUE_DETECTION_STYLE_1)

        self.setStyleSheet(ISSUE_DETECTION_STYLE_2 + ISSUE_EMPTY_STATE_STYLE)

    def refresh(self):
        self.df = self.main_window.current_df

        if self.df is None or self.df.empty:
            self.clear_data()
            self.status_label.setText(
                "Please upload a dataset from the Home page first."
            )
            return

        self.set_data_sections_visible(True)
        self.start_analysis()

    def clear_data(self):
        self.analysis_version += 1

        self.issues = None
        self.recommendations = None

        self.set_data_sections_visible(False)

        for table in [
            self.issues_table,
            self.recommendations_table,
        ]:
            table.clear()
            table.setRowCount(0)
            table.setColumnCount(0)

        self.issues_empty_state.hide()
        self.recommendations_empty_state.hide()
        self.issues_table.show()
        self.recommendations_table.show()

        self.issues_summary.setText(
            "No analysis has been performed yet."
        )

        self.recommendations_summary.setText(
            "No recommendations available yet."
        )

        self.progress.hide()

    def start_analysis(self):
        if self.df is None or self.df.empty:
            return

        self.analysis_version += 1
        version = self.analysis_version

        self.progress.show()

        self.status_label.setText(
            "Analyzing dataset... Please wait."
        )

        self.issues_summary.setText(
            "Detecting data quality issues..."
        )

        self.recommendations_summary.setText(
            "Generating cleaning recommendations..."
        )

        worker = IssueDetectionWorker(
            self.df.copy(deep=True)
        )

        self.workers.append(worker)

        worker.finished_analysis.connect(
            lambda issues, recommendations, v=version:
            self.on_analysis_finished(
                issues,
                recommendations,
                v
            )
        )

        worker.failed.connect(
            lambda error, v=version:
            self.on_analysis_failed(error, v)
        )

        worker.finished.connect(
            lambda w=worker: self.cleanup_worker(w)
        )

        worker.start()

    def cleanup_worker(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)

        worker.deleteLater()

    def on_analysis_finished(
        self,
        issues,
        recommendations,
        version
    ):
        if version != self.analysis_version:
            return

        self.issues = issues
        self.recommendations = recommendations

        self.progress.hide()

        self.status_label.setText(
            "Dataset analysis completed successfully."
        )

        self.update_issues_table()
        self.update_recommendations_table()

    def on_analysis_failed(self, error, version):
        if version != self.analysis_version:
            return

        self.progress.hide()

        self.status_label.setText(
            f"Analysis failed: {error}"
        )

        self.issues_empty_state.hide()
        self.recommendations_empty_state.hide()
        self.issues_table.show()
        self.recommendations_table.show()

        self.issues_summary.setText(
            "Issue detection could not be completed."
        )

        self.recommendations_summary.setText(
            "Recommendations could not be generated."
        )

    def fill_table(self, table, dataframe):
        fill_dataframe_table(table, dataframe, list_separator=", ", min_height=110, row_height=40, empty_if_none=False)

    def update_issues_table(self):
        if self.issues is None:
            return

        if self.issues.empty:
            self.issues_summary.setText("Analysis completed.")
            self.issues_table.hide()
            self.issues_empty_state.show()
            self.issues_table.setRowCount(0)
            self.issues_table.setColumnCount(0)
            return

        self.issues_empty_state.hide()
        self.issues_table.show()

        self.issues_summary.setText(
            f"{len(self.issues)} issues detected."
        )

        display_issues = self.issues.copy()

        if "Affected Rows" in display_issues.columns:
            display_issues = display_issues.drop(
                columns=["Affected Rows"]
            )

        self.fill_table(
            self.issues_table,
            display_issues
        )

    def update_recommendations_table(self):
        if self.recommendations is None:
            return

        if self.recommendations.empty:
            self.recommendations_summary.setText("Recommendations checked.")
            self.recommendations_table.hide()
            self.recommendations_empty_state.show()
            self.recommendations_table.setRowCount(0)
            self.recommendations_table.setColumnCount(0)
            return

        self.recommendations_empty_state.hide()
        self.recommendations_table.show()

        self.recommendations_summary.setText(
            f"{len(self.recommendations)} cleaning recommendations generated."
        )

        self.fill_table(
            self.recommendations_table,
            self.recommendations
        )
