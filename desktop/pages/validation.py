
import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QFrame,
    QFileDialog,
    QScrollArea,
    QSizePolicy,
)


from desktop.components.dialogs import show_message

from desktop.workers.validation_worker import ValidationWorker

from desktop.components.tables import WheelPassthroughTable
from desktop.components.inputs import WheelPassthroughComboBox, WheelPassthroughDoubleSpinBox

from desktop.components.sections import create_section
from desktop.components.metrics import create_metric_card

from desktop.styles.common import PAGE_CONTENT_MARGINS, PAGE_CONTENT_SPACING
from desktop.styles.pages import VALIDATION_STYLE_1




class ValidationPage(QWidget):

    RULE_TYPES = [
        "Data Types",
        "Required",
        "Unique",
        "Numeric Range",
        "Allowed Values",
        "Email Format",
    ]

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window

        self.rules = []
        self.results = None
        self.workers = []
        self.data_sections = []

        self.setup_ui()
        self.setup_style()

    def setup_ui(self):

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("validationScroll")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("validationContainer")
        self.scroll_content.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        self.content_layout = QVBoxLayout(
            self.scroll_content
        )
        self.content_layout.setContentsMargins(*PAGE_CONTENT_MARGINS)
        self.content_layout.setSpacing(PAGE_CONTENT_SPACING)

        self.status_label = QLabel(
            "Please upload a dataset from the Home page first."
        )
        self.status_label.setObjectName("validationStatus")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )

        self.content_layout.addWidget(self.status_label)

        self.create_rule_section()
        self.create_rules_section()
        self.create_results_section()

        self.content_layout.addStretch()

        self.scroll_area.setWidget(self.scroll_content)
        root_layout.addWidget(self.scroll_area)

        self.set_data_sections_visible(False)

    def create_section(self, title, description=None):
        section, layout = create_section(
            self.content_layout, title, description,
            object_name="section", margins=(20, 18, 20, 18), expanding=True
        )
        self.data_sections.append(section)
        return section, layout

    def set_data_sections_visible(self, visible):

        for section in self.data_sections:
            section.setVisible(visible)

        if not visible:
            self.status_label.setText(
                "Please upload a dataset from the Home page first."
            )

    def create_rule_section(self):

        section, layout = self.create_section(
            "Create Validation Rule",
            "Define conditions that your dataset must satisfy."
        )

        self.column_combo = WheelPassthroughComboBox()
        self.rule_combo = WheelPassthroughComboBox()
        self.rule_combo.addItems(self.RULE_TYPES)

        layout.addWidget(QLabel("Select Column"))
        layout.addWidget(self.column_combo)

        layout.addWidget(QLabel("Select Rule Type"))
        layout.addWidget(self.rule_combo)

        self.options_widget = QWidget()
        self.options_layout = QVBoxLayout(
            self.options_widget
        )
        self.options_layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(self.options_widget)

        self.rule_combo.currentTextChanged.connect(
            self.update_rule_options
        )

        self.add_rule_button = QPushButton("Add Rule")
        self.add_rule_button.setObjectName("primaryButton")
        self.add_rule_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.add_rule_button.clicked.connect(
            self.add_rule
        )

        layout.addWidget(self.add_rule_button)

        self.update_rule_options()

    def update_rule_options(self):

        while self.options_layout.count():
            item = self.options_layout.takeAt(0)

            widget = item.widget()

            if widget:
                widget.deleteLater()

            elif item.layout():
                while item.layout().count():
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

        rule_type = self.rule_combo.currentText()

        if rule_type == "Data Types":

            self.expected_type_combo = WheelPassthroughComboBox()
            self.expected_type_combo.addItems([
                "Integer",
                "Float",
                "String",
                "Date",
            ])

            self.options_layout.addWidget(
                QLabel("Expected Data Type")
            )
            self.options_layout.addWidget(
                self.expected_type_combo
            )

        elif rule_type == "Numeric Range":

            row = QHBoxLayout()

            self.minimum_input = WheelPassthroughDoubleSpinBox()
            self.maximum_input = WheelPassthroughDoubleSpinBox()

            for spinbox in (
                self.minimum_input,
                self.maximum_input
            ):
                spinbox.setRange(
                    -1_000_000_000,
                    1_000_000_000
                )
                spinbox.setDecimals(4)
                spinbox.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Fixed
                )

            self.minimum_input.setValue(0)
            self.maximum_input.setValue(100)

            minimum_layout = QVBoxLayout()
            minimum_layout.addWidget(QLabel("Minimum Value"))
            minimum_layout.addWidget(self.minimum_input)

            maximum_layout = QVBoxLayout()
            maximum_layout.addWidget(QLabel("Maximum Value"))
            maximum_layout.addWidget(self.maximum_input)

            row.addLayout(minimum_layout)
            row.addLayout(maximum_layout)

            self.options_layout.addLayout(row)

        elif rule_type == "Allowed Values":

            self.allowed_values_input = QLineEdit()
            self.allowed_values_input.setPlaceholderText(
                "Enter values separated by commas"
            )

            self.options_layout.addWidget(
                QLabel("Allowed Values")
            )
            self.options_layout.addWidget(
                self.allowed_values_input
            )

    def create_rules_section(self):

        section, layout = self.create_section(
            "Current Validation Rules",
            "Review and manage your validation rules."
        )

        self.rules_table = WheelPassthroughTable()
        self.rules_table.setColumnCount(5)
        self.rules_table.setHorizontalHeaderLabels([
            "Column",
            "Rule",
            "Status",
            "Affected Rows",
            "Details",
        ])

        self.configure_table(self.rules_table)
        layout.addWidget(self.rules_table)

        manage_label = QLabel("Manage Rules")
        manage_label.setObjectName("subsectionTitle")
        layout.addWidget(manage_label)

        self.remove_rule_combo = WheelPassthroughComboBox()
        self.remove_rule_combo.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        remove_layout = QHBoxLayout()
        remove_layout.addWidget(self.remove_rule_combo)

        self.remove_button = QPushButton("Remove Selected")
        self.remove_button.clicked.connect(
            self.remove_rule
        )

        remove_layout.addWidget(self.remove_button)
        layout.addLayout(remove_layout)

        action_layout = QHBoxLayout()

        self.run_all_button = QPushButton(
            "Run All Validation Rules"
        )
        self.run_all_button.setObjectName("primaryButton")
        self.run_all_button.clicked.connect(
            self.run_all_rules
        )

        self.clear_button = QPushButton("Clear All Rules")
        self.clear_button.clicked.connect(
            self.clear_rules
        )

        action_layout.addWidget(self.run_all_button)
        action_layout.addWidget(self.clear_button)

        layout.addLayout(action_layout)

        self.rules_count_label = QLabel("0 rules created")
        self.rules_count_label.setObjectName("sectionDescription")
        layout.addWidget(self.rules_count_label)

    def create_results_section(self):

        section, layout = self.create_section(
            "Latest Validation Results",
            "Results from the most recent full validation run."
        )

        self.results_section = section

        self.metrics_layout = QHBoxLayout()
        self.metrics_layout.setSpacing(10)

        self.total_metric = self.create_metric(
            "Total Rules", "0"
        )
        self.passed_metric = self.create_metric(
            "Passed", "0"
        )
        self.failed_metric = self.create_metric(
            "Failed", "0"
        )
        self.affected_metric = self.create_metric(
            "Affected Rows", "0"
        )

        for metric in (
            self.total_metric,
            self.passed_metric,
            self.failed_metric,
            self.affected_metric,
        ):
            self.metrics_layout.addWidget(metric, 1)

        layout.addLayout(self.metrics_layout)

        self.results_table = WheelPassthroughTable()
        self.results_table.setColumnCount(5)
        self.results_table.setHorizontalHeaderLabels([
            "Column",
            "Rule",
            "Affected Rows",
            "Status",
            "Details",
        ])

        self.configure_table(self.results_table)
        layout.addWidget(self.results_table)

        self.export_button = QPushButton(
            "Download Validation Report"
        )
        self.export_button.clicked.connect(
            self.export_report
        )

        layout.addWidget(self.export_button)

        self.results_section.hide()

    def create_metric(self, title, value):
        frame, _ = create_metric_card(
            title,
            value,
            margins=(10, 12, 10, 12),
            minimum_width=0,
            expanding=True,
            wrap_title=True,
        )
        return frame

    def configure_table(self, table):

        table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)

        table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        table.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        header = table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setStretchLastSection(True)

        table.setMinimumHeight(150)
        table.setMaximumHeight(300)

    def refresh(self):

        df = self.main_window.current_df

        self.rules = self.main_window.validation_rules

        if (
            df is None
            or df.empty
            or len(df.columns) == 0
        ):

            self.clear_data()

            self.column_combo.setEnabled(False)
            self.add_rule_button.setEnabled(False)
            self.run_all_button.setEnabled(False)

            return

        self.set_data_sections_visible(True)

        self.column_combo.clear()
        self.column_combo.addItems([
            str(column) for column in df.columns
        ])

        self.status_label.setText(
            f"Dataset ready: {len(df):,} rows and "
            f"{len(df.columns):,} columns."
        )

        self.column_combo.setEnabled(True)
        self.rule_combo.setEnabled(True)
        self.add_rule_button.setEnabled(True)
        self.run_all_button.setEnabled(bool(self.rules))

        self.update_rules_table()

        saved_results = self.main_window.validation_results

        if saved_results:
            self.results = pd.DataFrame(saved_results)
            self.update_results_display()
        else:
            self.results = None
            self.results_section.hide()

    def add_rule(self):

        df = self.main_window.current_df

        if df is None or df.empty:
            return

        column = self.column_combo.currentText()
        rule_type = self.rule_combo.currentText()

        rule = {
            "column": column,
            "type": rule_type,
        }

        if rule_type == "Data Types":

            rule["expected_type"] = (
                self.expected_type_combo.currentText()
            )

        elif rule_type == "Numeric Range":

            minimum = self.minimum_input.value()
            maximum = self.maximum_input.value()

            if minimum > maximum:
                show_message(
                    self,
                    "Invalid Range",
                    "Minimum value cannot exceed maximum value.",
                    "warning",
                )
                return

            rule["min"] = minimum
            rule["max"] = maximum

        elif rule_type == "Allowed Values":

            values = [
                value.strip()
                for value in
                self.allowed_values_input.text().split(",")
                if value.strip()
            ]

            if not values:
                show_message(
                    self,
                    "Missing Values",
                    "Please enter at least one allowed value.",
                    "warning",
                )
                return

            rule["values"] = values

        self.start_validation(
            [rule],
            "Checking validation rule...",
            "add",
            rule
        )

    def remove_rule(self):

        index = self.remove_rule_combo.currentIndex()

        if index < 0 or index >= len(self.rules):
            return

        self.rules.pop(index)

        self.main_window.validation_rules = self.rules
        self.main_window.validation_results = []

        self.results = None

        self.update_rules_table()
        self.results_section.hide()

    def clear_rules(self):

        if not self.rules:
            return

        self.rules.clear()

        self.main_window.validation_rules = []
        self.main_window.validation_results = []

        self.results = None

        self.update_rules_table()
        self.results_section.hide()

    def run_all_rules(self):

        if not self.rules:
            return

        self.start_validation(
            self.rules,
            "Running all validation rules...",
            "all"
        )

    def start_validation(
        self,
        rules,
        message,
        mode,
        new_rule=None
    ):

        df = self.main_window.current_df

        if df is None:
            return

        self.set_busy(True)
        self.status_label.setText(message)

        worker = ValidationWorker(df, rules)

        worker.finished.connect(
            lambda results: self.on_validation_finished(
                results, mode, new_rule
            )
        )

        worker.failed.connect(
            self.on_validation_failed
        )

        worker.finished.connect(
            lambda: self.cleanup_worker(worker)
        )

        worker.failed.connect(
            lambda: self.cleanup_worker(worker)
        )

        self.workers.append(worker)
        worker.start()

    def on_validation_finished(
        self,
        results,
        mode,
        new_rule=None
    ):

        self.set_busy(False)

        if results.empty:
            self.status_label.setText(
                "No validation results were returned."
            )
            return

        if mode == "add":

            result = results.iloc[0]

            new_rule["status"] = result["Status"]
            new_rule["details"] = result["Details"]
            new_rule["affected_rows"] = int(
                result["Affected Rows"]
            )

            self.rules.append(new_rule)

            self.main_window.validation_rules = self.rules
            self.main_window.validation_results = []

            self.results = None
            self.results_section.hide()

            self.status_label.setText(
                "Rule added and checked successfully."
            )

        else:

            for index, result in results.iterrows():

                self.rules[index]["status"] = result["Status"]
                self.rules[index]["details"] = result["Details"]
                self.rules[index]["affected_rows"] = int(
                    result["Affected Rows"]
                )

            self.main_window.validation_rules = self.rules

            self.results = results.copy()

            self.main_window.validation_results = (
                results.to_dict("records")
            )

            self.update_results_display()

            self.status_label.setText(
                "Validation completed successfully."
            )

        self.update_rules_table()

    def on_validation_failed(self, error):

        self.set_busy(False)

        self.status_label.setText(
            "Validation failed."
        )

        show_message(
            self,
            "Validation Error",
            error,
            "error",
        )

    def cleanup_worker(self, worker):

        if worker in self.workers:
            self.workers.remove(worker)

        worker.deleteLater()

    def set_busy(self, busy):

        self.add_rule_button.setEnabled(not busy)
        self.run_all_button.setEnabled(
            not busy and bool(self.rules)
        )

        self.remove_button.setEnabled(not busy)
        self.clear_button.setEnabled(not busy)
        self.column_combo.setEnabled(not busy)
        self.rule_combo.setEnabled(not busy)

    def update_rules_table(self):

        self.rules_table.setRowCount(len(self.rules))
        self.remove_rule_combo.clear()

        for index, rule in enumerate(self.rules):

            values = [
                rule["column"],
                rule["type"],
                rule.get("status", "Not checked"),
                str(rule.get("affected_rows", 0)),
                rule.get("details", ""),
            ]

            for column_index, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                if column_index == 2:
                    if value == "Passed":
                        item.setForeground(
                            Qt.GlobalColor.green
                        )
                    elif value == "Failed":
                        item.setForeground(
                            Qt.GlobalColor.red
                        )

                self.rules_table.setItem(
                    index,
                    column_index,
                    item
                )

            self.remove_rule_combo.addItem(
                f"{rule['column']} — {rule['type']}",
                index
            )

        self.rules_count_label.setText(
            f"{len(self.rules)} rules created"
        )

        self.run_all_button.setEnabled(bool(self.rules))

    def update_results_display(self):

        if self.results is None or self.results.empty:
            self.results_section.hide()
            return

        results = self.results

        total = len(results)
        passed = int(
            (results["Status"] == "Passed").sum()
        )
        failed = int(
            (results["Status"] == "Failed").sum()
        )
        affected = int(
            results["Affected Rows"].sum()
        )

        self.total_metric.value_label.setText(str(total))
        self.passed_metric.value_label.setText(str(passed))
        self.failed_metric.value_label.setText(str(failed))
        self.affected_metric.value_label.setText(
            f"{affected:,}"
        )

        self.results_table.setRowCount(total)

        columns = [
            "Column",
            "Rule",
            "Affected Rows",
            "Status",
            "Details",
        ]

        for row_index, (_, result) in enumerate(
            results.iterrows()
        ):

            for column_index, column in enumerate(columns):

                value = result[column]

                item = QTableWidgetItem(str(value))

                if column == "Status":
                    if value == "Passed":
                        item.setForeground(
                            Qt.GlobalColor.green
                        )
                    else:
                        item.setForeground(
                            Qt.GlobalColor.red
                        )

                self.results_table.setItem(
                    row_index,
                    column_index,
                    item
                )

        self.results_section.show()

    def export_report(self):

        if self.results is None or self.results.empty:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Validation Report",
            "validation_report.csv",
            "CSV Files (*.csv)"
        )

        if not file_path:
            return

        try:

            if not file_path.lower().endswith(".csv"):
                file_path += ".csv"

            self.results.to_csv(
                file_path,
                index=False,
                encoding="utf-8-sig"
            )

            show_message(
                self,
                "Export Successful",
                "Validation report exported successfully.",
                "success",
            )

        except Exception as error:

            show_message(
                self,
                "Export Error",
                str(error),
                "error",
            )

    def setup_style(self):

        self.setStyleSheet(VALIDATION_STYLE_1)

    def clear_data(self):

        self.rules.clear()
        self.results = None

        self.main_window.validation_rules = []
        self.main_window.validation_results = []

        self.column_combo.clear()
        self.update_rules_table()

        self.results_table.clearContents()
        self.results_table.setRowCount(0)

        self.results_section.hide()

        self.add_rule_button.setEnabled(False)
        self.run_all_button.setEnabled(False)
        self.remove_button.setEnabled(False)
        self.clear_button.setEnabled(False)
        self.column_combo.setEnabled(False)
        self.rule_combo.setEnabled(False)

        self.set_data_sections_visible(False)
