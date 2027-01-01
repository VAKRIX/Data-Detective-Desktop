
import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QScrollArea,
    QPushButton,
    QCheckBox,
    QLineEdit,
    QHeaderView,
    QAbstractItemView,
    QProgressBar,
    QFileDialog,
    QGridLayout,
)

from desktop.components.dialogs import show_message

from desktop.workers.cleaning_worker import CleaningWorker

from desktop.components.tables import WheelPassthroughTable, fill_dataframe_table

from desktop.components.sections import create_section
from desktop.components.inputs import WheelPassthroughComboBox



from engines.issue_detector import detect_issues
from engines.recommender import generate_recommendations

from desktop.styles.common import PAGE_CONTENT_MARGINS, PAGE_CONTENT_SPACING
from desktop.styles.pages import DATA_CLEANING_STYLE_1


OPERATION_OPTIONS = [
    "Remove Duplicate Rows",
    "Fill Missing Values",
    "Standardize Text Values",
    "Convert Data Types",
    "Fix Date Formats",
    "Handle Outliers",
]

EXPLANATIONS = {
    "Remove Duplicate Rows":
        "Removes completely identical rows while keeping the first occurrence.",

    "Fill Missing Values":
        "Fills missing numeric, text, categorical, and date values using your selected method.",

    "Standardize Text Values":
        "Removes unnecessary spaces and standardizes case-only text variations. Email columns are skipped.",

    "Convert Data Types":
        "Converts selected columns to Numeric, Date/Time, or Text.",

    "Fix Date Formats":
        "Parses selected columns using your chosen day/month interpretation.",

    "Handle Outliers":
        "Detects numeric outliers using the 1.5 × IQR rule and lets you cap them or set them as missing.",
}


class DataCleaningPage(QWidget):

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window
        self.df = None
        self.working_df = None
        self.revision = 0
        self.workers = []
        self.recommendations = []
        self.operation_checks = {}
        self.column_checks = {}
        self.fill_controls = {}
        self.operation_configs = {}
        self.last_result = None
        self.source_token = None
        self.analysis_key = None
        self.data_sections = []

        self.setup_ui()
        self.apply_style()

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setObjectName("cleaningScroll")
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("QScrollArea#cleaningScroll { background: #111827; border: none; }")
        self.scroll.viewport().setStyleSheet("background-color: #111827;")
        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.container = QWidget()
        self.container.setObjectName("cleaningContainer")
        self.container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.content = QVBoxLayout(self.container)
        self.content.setContentsMargins(*PAGE_CONTENT_MARGINS)
        self.content.setSpacing(PAGE_CONTENT_SPACING)
        self.content.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.status_label = QLabel(
            "Please upload a dataset from the Home page first."
        )
        self.status_label.setObjectName("cleaningStatus")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        self.content.addWidget(
            self.status_label,
            alignment=Qt.AlignmentFlag.AlignTop
        )

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setMaximumHeight(5)
        self.progress.hide()
        self.content.addWidget(self.progress)

        self.setup_operations()
        self.setup_results()

        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll)

        self.set_data_sections_visible(False)

    def create_section(self, title, description=None):
        section, layout = create_section(
            self.content, title, description,
            object_name="contentSection", margins=(18, 18, 18, 18), expanding=False
        )
        section.setStyleSheet(
            "QFrame#contentSection { "
            "background-color: #1F2937; "
            "border: 1px solid #374151; "
            "border-radius: 10px; }"
        )
        self.data_sections.append(section)
        return layout

    def set_data_sections_visible(self, visible):
        for section in self.data_sections:
            section.setVisible(visible)

        self.progress.setVisible(
            visible and self.progress.isVisible()
        )

        self.status_label.setVisible(True)

        if not visible:
            self.status_label.setText(
                "Please upload a dataset from the Home page first."
            )

    def setup_operations(self):
        layout = self.create_section(
            "Choose Cleaning Operations",
            "Select one or more operations to apply to your working dataset."
        )

        self.operation_grid = QGridLayout()
        self.operation_grid.setHorizontalSpacing(22)
        self.operation_grid.setVerticalSpacing(0)
        layout.addLayout(self.operation_grid)

        for index, operation in enumerate(OPERATION_OPTIONS):
            checkbox = QCheckBox(operation)
            checkbox.setObjectName("operationCheck")
            checkbox.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            checkbox.setAutoFillBackground(False)
            checkbox.setStyleSheet(
                "QCheckBox#operationCheck { background: transparent; "
                "border: none; padding: 12px 8px; } "
                "QCheckBox#operationCheck:hover { background: transparent; "
                "border: none; }"
            )
            checkbox.stateChanged.connect(
                self.rebuild_settings
            )

            self.operation_checks[operation] = checkbox

            self.operation_grid.addWidget(
                checkbox,
                index // 2,
                index % 2
            )

        self.settings_layout = self.create_section(
            "Operation Settings",
            "Configure columns and options for each selected operation."
        )

        self.apply_button = QPushButton("Apply Cleaning")
        self.apply_button.setObjectName("primaryButton")
        self.apply_button.clicked.connect(self.start_cleaning)

        self.settings_layout.addWidget(self.apply_button)

    def setup_results(self):
        summary_layout = self.create_section(
            "Last Cleaning Result",
            "Results from the most recently completed cleaning operation."
        )

        self.result_label = QLabel(
            "No cleaning operation has been completed yet."
        )
        self.result_label.setObjectName("resultLabel")
        self.result_label.setWordWrap(True)
        summary_layout.addWidget(self.result_label)

        self.log_table = WheelPassthroughTable()
        self.configure_table(self.log_table)
        summary_layout.addWidget(self.log_table)

        preview_layout = self.create_section(
            "Cleaned Dataset",
            "Preview of the first 20 rows of your working dataset."
        )

        self.preview_table = WheelPassthroughTable()
        self.configure_table(self.preview_table)
        preview_layout.addWidget(self.preview_table)

        buttons = QHBoxLayout()
        buttons.addStretch()

        self.export_button = QPushButton(
            "Download Cleaned Dataset (.xlsx)"
        )
        self.export_button.setObjectName("exportButton")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_dataset)

        buttons.addWidget(self.export_button)
        preview_layout.addLayout(buttons)

    def configure_table(self, table):
        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(36)

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        table.horizontalHeader().setMinimumSectionSize(110)

        table.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        table.setMinimumHeight(120)

    def fill_table(self, table, dataframe):
        fill_dataframe_table(table, dataframe, min_height=120, row_height=36, empty_if_none=True)

    def refresh(self):
        source = self.main_window.current_df

        if source is None or source.empty:
            self.clear_data()
            return

        source_token = (
            getattr(self.main_window, "current_file", None),
            getattr(self.main_window, "active_sheet_name", None),
        )

        if (
            self.df is None
            or source_token != self.source_token
        ):
            self.df = source.copy(deep=True)
            self.working_df = source.copy(deep=True)
            self.source_token = source_token
            self.revision = 0
            self.last_result = None
            self.analysis_key = None
            self.clear_selections()

        self.set_data_sections_visible(True)

        current_key = (
            self.source_token,
            self.revision,
        )

        if self.analysis_key != current_key:
            self.analyze_recommendations()
            self.analysis_key = current_key
            self.update_preview()
            self.update_result()

        self.export_button.setEnabled(self.revision > 0)

    def clear_data(self):
        self.df = None
        self.working_df = None
        self.recommendations = []
        self.revision = 0
        self.last_result = None
        self.source_token = None
        self.analysis_key = None

        self.clear_selections()
        self.update_operation_labels()

        self.preview_table.clear()
        self.preview_table.setRowCount(0)
        self.preview_table.setColumnCount(0)

        self.log_table.clear()
        self.log_table.setRowCount(0)
        self.log_table.setColumnCount(0)

        self.result_label.setText(
            "No cleaning operation has been completed yet."
        )

        self.progress.hide()
        self.apply_button.setEnabled(True)
        self.export_button.setEnabled(False)

        self.set_data_sections_visible(False)

    def clear_selections(self):
        for checkbox in self.operation_checks.values():
            checkbox.blockSignals(True)
            checkbox.setChecked(False)
            checkbox.blockSignals(False)

        self.column_checks.clear()
        self.fill_controls.clear()
        self.operation_configs.clear()
        self.rebuild_settings()

    def analyze_recommendations(self):
        try:
            detected = detect_issues(self.working_df)
            generated = generate_recommendations(self.working_df)

            self.recommendations = self.build_recommendations(
                self.working_df,
                detected,
                generated,
            )

            self.update_operation_labels()

            if self.recommendations:
                self.status_label.setText(
                    f"Found {len(self.recommendations)} cleaning recommendations."
                )
            else:
                self.status_label.setText(
                    "No cleaning recommendations found."
                )

        except Exception as error:
            self.recommendations = []
            self.status_label.setText(
                f"Recommendation analysis failed: {error}"
            )
            self.update_operation_labels()

    def build_recommendations(self, df, detected, generated):
        recommendations = []

        def safe_count(value):
            try:
                if pd.isna(value):
                    return 0
                return int(value)
            except (TypeError, ValueError):
                return 0

        def add(
            operation,
            columns,
            count,
            reason,
            priority="Review",
            issue=None,
        ):
            if operation not in OPERATION_OPTIONS:
                return

            valid_columns = [
                column for column in columns
                if column in df.columns
            ]

            if operation == "Remove Duplicate Rows":
                valid_columns = []

            recommendations.append({
                "operation": operation,
                "columns": valid_columns,
                "count": safe_count(count),
                "reason": str(reason),
                "priority": str(priority),
                "issue": str(issue or operation),
            })

        if detected is not None and not detected.empty:
            for _, row in detected.iterrows():
                issue = str(row.get("Issue Type", ""))
                column = row.get("Column")
                count = safe_count(row.get("Affected Rows", 0))
                description = str(row.get("Description", ""))

                valid_column = (
                    isinstance(column, str)
                    and column in df.columns
                )

                if issue == "Duplicate Rows":
                    add(
                        "Remove Duplicate Rows",
                        [],
                        count,
                        description,
                        "High",
                        issue,
                    )

                elif issue == "Missing Values" and valid_column:
                    add(
                        "Fill Missing Values",
                        [column],
                        count,
                        description + " Choose a suitable filling method.",
                        "High",
                        issue,
                    )

                elif issue == "Inconsistent Text" and valid_column:
                    if "email" not in column.lower():
                        add(
                            "Standardize Text Values",
                            [column],
                            count,
                            description,
                            "Medium",
                            issue,
                        )

                elif issue == "Potential Outliers" and valid_column:
                    if pd.api.types.is_numeric_dtype(df[column]):
                        add(
                            "Handle Outliers",
                            [column],
                            count,
                            description + " Review the treatment before applying.",
                            "Review",
                            issue,
                        )

                elif issue in {
                    "Possible Numeric Stored as Text",
                    "Numeric Stored as Text",
                } and valid_column:
                    add(
                        "Convert Data Types",
                        [column],
                        count,
                        description + " Suggested target type: Numeric.",
                        "Medium",
                        issue,
                    )

                elif issue in {
                    "Date Format / Data Type",
                    "Date Values Stored as Text",
                } and valid_column:
                    add(
                        "Fix Date Formats",
                        [column],
                        count,
                        description + " Review day/month interpretation.",
                        "Medium",
                        issue,
                    )

        if generated is not None and not generated.empty:
            for _, row in generated.iterrows():
                issue = str(row.get("Issue", ""))
                recommendation = str(row.get("Recommendation", ""))
                description = str(row.get("Description", ""))
                count = safe_count(row.get("Affected Records", 0))
                priority = str(row.get("Priority", "Review"))

                raw_columns = row.get("Columns", [])

                if isinstance(raw_columns, (list, tuple, set)):
                    columns = [
                        column for column in raw_columns
                        if column in df.columns
                    ]
                else:
                    columns = []

                reason = description or recommendation

                if issue == "Duplicate Rows":
                    add(
                        "Remove Duplicate Rows",
                        [],
                        count,
                        reason,
                        priority,
                        issue,
                    )

                elif issue == "Missing Values":
                    add(
                        "Fill Missing Values",
                        columns,
                        count,
                        reason,
                        priority,
                        issue,
                    )

                elif issue.startswith("Inconsistent Text in "):
                    column = issue.replace(
                        "Inconsistent Text in ", "", 1
                    )

                    if column in df.columns and "email" not in column.lower():
                        add(
                            "Standardize Text Values",
                            [column],
                            count,
                            reason,
                            priority,
                            "Inconsistent Text",
                        )

                elif issue.startswith("Potential Outliers in "):
                    column = issue.replace(
                        "Potential Outliers in ", "", 1
                    )

                    if column in df.columns:
                        add(
                            "Handle Outliers",
                            [column],
                            count,
                            reason,
                            priority,
                            "Potential Outliers",
                        )

                elif issue.startswith(
                    "Possible Numeric Stored as Text in "
                ):
                    column = issue.replace(
                        "Possible Numeric Stored as Text in ", "", 1
                    )

                    if column in df.columns:
                        add(
                            "Convert Data Types",
                            [column],
                            count,
                            reason,
                            priority,
                            "Possible Numeric Stored as Text",
                        )

                elif issue.startswith("Date Values Stored as Text in "):
                    column = issue.replace(
                        "Date Values Stored as Text in ", "", 1
                    )

                    if column in df.columns:
                        add(
                            "Fix Date Formats",
                            [column],
                            count,
                            reason,
                            priority,
                            "Date Format / Data Type",
                        )

        unique = []
        seen = set()

        for item in recommendations:
            key = (
                item["operation"],
                tuple(map(str, item["columns"])),
                item["issue"],
            )

            if key not in seen:
                seen.add(key)
                unique.append(item)

        return unique

    def update_operation_labels(self):
        for operation, checkbox in self.operation_checks.items():
            recommended = any(
                item["operation"] == operation
                for item in self.recommendations
            )

            checkbox.setText(
                f"⭐ {operation} — Recommended"
                if recommended else operation
            )

    def get_recommended_columns(self, operation):
        result = []

        for item in self.recommendations:
            if item["operation"] == operation:
                for column in item["columns"]:
                    if column not in result:
                        result.append(column)

        return result

    def get_operation_recommendations(self, operation):
        return [
            item for item in self.recommendations
            if item["operation"] == operation
        ]

    def get_missing_columns(self):
        return [
            column for column in self.working_df.columns
            if self.working_df[column].isna().any()
        ]

    def get_date_columns(self):
        return self.get_recommended_columns(
            "Fix Date Formats"
        )

    def get_outlier_columns(self):
        return self.get_recommended_columns(
            "Handle Outliers"
        )

    def get_data_type(self, series):
        if pd.api.types.is_datetime64_any_dtype(series):
            return "Date/Time"

        if pd.api.types.is_numeric_dtype(series):
            return "Numeric"

        return "Text"

    def get_selected_operations(self):
        return [
            operation
            for operation, checkbox in self.operation_checks.items()
            if checkbox.isChecked()
        ]

    def rebuild_settings(self):
        while self.settings_layout.count() > 1:
            item = self.settings_layout.takeAt(0)

            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

            layout = item.layout()
            if layout is not None:
                while layout.count():
                    child = layout.takeAt(0)
                    child_widget = child.widget()
                    if child_widget is not None:
                        child_widget.deleteLater()

        self.column_checks.clear()
        self.fill_controls.clear()
        self.operation_configs.clear()

        if self.working_df is None:
            return

        selected = self.get_selected_operations()

        if not selected:
            label = QLabel("Select one or more cleaning operations.")
            label.setObjectName("sectionDescription")
            self.settings_layout.insertWidget(0, label)
            return

        for operation in selected:
            self.build_operation_settings(operation)

    def build_operation_settings(self, operation):
        insert_position = self.settings_layout.count() - 1

        heading = QLabel(operation)
        heading.setObjectName("operationTitle")
        heading.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        heading.setAutoFillBackground(False)
        heading.setStyleSheet(
            "QLabel#operationTitle { background: transparent; border: none; }"
        )
        self.settings_layout.insertWidget(
            insert_position,
            heading,
        )

        description = QLabel(EXPLANATIONS[operation])
        description.setObjectName("sectionDescription")
        description.setWordWrap(True)

        self.settings_layout.insertWidget(
            self.settings_layout.count() - 1,
            description,
        )

        operation_recommendations = (
            self.get_operation_recommendations(operation)
        )

        for item in operation_recommendations:
            priority = item["priority"]
            issue = item["issue"]
            count = item["count"]
            reason = item["reason"]

            recommendation_label = QLabel(
                f"{issue}  |  Priority: {priority}  |  "
                f"Affected rows: {count:,}"
            )
            recommendation_label.setObjectName(
                "recommendationLabel"
            )
            recommendation_label.setWordWrap(True)

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                recommendation_label,
            )

            reason_label = QLabel(reason)
            reason_label.setObjectName("sectionDescription")
            reason_label.setWordWrap(True)

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                reason_label,
            )

        recommended = self.get_recommended_columns(operation)

        if operation == "Remove Duplicate Rows":
            count = int(self.working_df.duplicated().sum())

            label = QLabel(
                f"{count:,} duplicate rows found."
                if count
                else "No duplicate rows found."
            )
            label.setObjectName("sectionDescription")

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                label,
            )

            self.operation_configs[operation] = {
                "columns": list(self.working_df.columns),
                "options": {},
            }
            return

        if operation == "Fill Missing Values":
            eligible = self.get_missing_columns()

        elif operation == "Standardize Text Values":
            eligible = [
                column for column in self.working_df.select_dtypes(
                    include=["object", "string"]
                ).columns
                if "email" not in str(column).lower()
            ]

        elif operation == "Fix Date Formats":
            eligible = self.get_date_columns()

        elif operation == "Handle Outliers":
            eligible = self.get_outlier_columns()

        elif operation == "Convert Data Types":
            eligible = recommended or list(self.working_df.columns)

        else:
            eligible = list(self.working_df.columns)

        if not eligible:
            label = QLabel("No eligible columns available.")
            label.setObjectName("sectionDescription")

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                label,
            )

        grid = QGridLayout()
        selected_columns = []

        for index, column in enumerate(eligible):
            checkbox = QCheckBox(str(column))
            checkbox.setObjectName("cleaningColumnCheck")
            checkbox.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            checkbox.setAutoFillBackground(False)
            checkbox.setStyleSheet(
                "QCheckBox#cleaningColumnCheck { background: transparent; "
                "border: none; }"
            )
            checkbox.setChecked(column in recommended)

            checkbox.stateChanged.connect(
                lambda state, op=operation:
                self.update_operation_config(op)
            )

            self.column_checks[(operation, column)] = checkbox

            if checkbox.isChecked():
                selected_columns.append(column)

            grid.addWidget(
                checkbox,
                index // 2,
                index % 2,
            )

        self.settings_layout.insertLayout(
            self.settings_layout.count() - 1,
            grid,
        )

        options = {}

        if operation == "Fill Missing Values":
            for column in eligible:
                data_type = self.get_data_type(
                    self.working_df[column]
                )

                row = QHBoxLayout()
                row.addWidget(QLabel(f"{column} ({data_type})"))

                combo = WheelPassthroughComboBox()

                if data_type == "Numeric":
                    combo.addItems([
                        "Mean",
                        "Median",
                        "Mode",
                        "Custom Value",
                    ])
                    combo.setCurrentText("Median")
                else:
                    combo.addItems([
                        "Mode",
                        "Custom Value",
                        "Leave Missing",
                    ])
                    combo.setCurrentText("Mode")

                value_input = QLineEdit()
                value_input.setPlaceholderText(
                    "Enter custom value"
                )
                value_input.setEnabled(False)

                combo.currentTextChanged.connect(
                    lambda value, field=value_input:
                    field.setEnabled(value == "Custom Value")
                )

                row.addWidget(combo)
                row.addWidget(value_input)

                self.settings_layout.insertLayout(
                    self.settings_layout.count() - 1,
                    row,
                )

                self.fill_controls[column] = (
                    combo,
                    value_input,
                )

            options["methods"] = {}
            options["custom_values"] = {}

        elif operation == "Convert Data Types":
            target = WheelPassthroughComboBox()
            target.addItems([
                "Numeric",
                "Date/Time",
                "Text",
            ])

            if any(
                item["issue"] in {
                    "Date Format / Data Type",
                    "Date Values Stored as Text",
                }
                for item in operation_recommendations
            ):
                target.setCurrentText("Date/Time")

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                target,
            )
            options["target_type"] = target

        elif operation == "Fix Date Formats":
            dayfirst = QCheckBox(
                "Interpret dates as day/month/year"
            )
            dayfirst.setChecked(True)

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                dayfirst,
            )
            options["dayfirst"] = dayfirst

        elif operation == "Handle Outliers":
            treatment = WheelPassthroughComboBox()
            treatment.addItems([
                "Cap",
                "Set missing",
            ])

            self.settings_layout.insertWidget(
                self.settings_layout.count() - 1,
                treatment,
            )
            options["outlier_treatment"] = treatment

        self.operation_configs[operation] = {
            "columns": selected_columns,
            "options": options,
        }

    def update_operation_config(self, operation):
        config = self.operation_configs.get(operation)

        if config is None:
            return

        config["columns"] = [
            column
            for (op, column), checkbox in self.column_checks.items()
            if op == operation and checkbox.isChecked()
        ]

    def collect_configs(self):
        configs = {}

        for operation in self.get_selected_operations():
            config = self.operation_configs[operation]

            columns = [
                column
                for (op, column), checkbox in self.column_checks.items()
                if op == operation and checkbox.isChecked()
            ]

            if operation == "Remove Duplicate Rows":
                columns = list(self.working_df.columns)

            raw_options = config["options"]
            options = {}

            if operation == "Fill Missing Values":
                methods = {}
                custom_values = {}

                for column in columns:
                    if column not in self.fill_controls:
                        continue

                    combo, value_input = self.fill_controls[column]

                    methods[column] = combo.currentText()
                    custom_values[column] = value_input.text()

                    if (
                        combo.currentText() == "Custom Value"
                        and not value_input.text().strip()
                    ):
                        raise ValueError(
                            f"Enter a custom value for: {column}"
                        )

                options = {
                    "methods": methods,
                    "custom_values": custom_values,
                }

            elif operation == "Convert Data Types":
                options["target_type"] = (
                    raw_options["target_type"].currentText()
                )

            elif operation == "Fix Date Formats":
                options["dayfirst"] = (
                    raw_options["dayfirst"].isChecked()
                )

            elif operation == "Handle Outliers":
                options["outlier_treatment"] = (
                    raw_options["outlier_treatment"].currentText()
                )

            if operation != "Remove Duplicate Rows" and not columns:
                raise ValueError(
                    f"Select at least one column for: {operation}"
                )

            configs[operation] = {
                "columns": columns,
                "options": options,
            }

        return configs

    def get_eligible_columns(self, operation):
        if operation == "Fill Missing Values":
            return self.get_missing_columns()

        if operation == "Standardize Text Values":
            return [
                column for column in self.working_df.select_dtypes(
                    include=["object", "string"]
                ).columns
                if "email" not in str(column).lower()
            ]

        if operation == "Fix Date Formats":
            return self.get_date_columns()

        if operation == "Handle Outliers":
            return self.get_outlier_columns()

        return list(self.working_df.columns)

    def start_cleaning(self):
        if self.working_df is None:
            return

        operations = self.get_selected_operations()

        if not operations:
            show_message(
                self,
                "No Operation Selected",
                "Select at least one cleaning operation.",
                "warning",
            )
            return

        try:
            configs = self.collect_configs()

        except Exception as error:
            show_message(
                self,
                "Invalid Settings",
                str(error),
                "warning",
            )
            return

        self.apply_button.setEnabled(False)
        self.progress.show()
        self.status_label.setText(
            "Cleaning your dataset... Please wait."
        )

        worker = CleaningWorker(
            self.working_df.copy(deep=True),
            operations,
            configs,
        )

        self.workers.append(worker)

        worker.finished_cleaning.connect(
            lambda result, w=worker:
            self.on_cleaning_finished(result, w)
        )

        worker.failed.connect(
            lambda error, w=worker:
            self.on_cleaning_failed(error, w)
        )

        worker.finished.connect(
            lambda w=worker:
            self.cleanup_worker(w)
        )

        worker.start()

    def cleanup_worker(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)

        worker.deleteLater()

    def on_cleaning_finished(self, result, worker):
        self.working_df = result["dataframe"].copy(deep=True)
        self.main_window.working_df = self.working_df.copy(deep=True)

        self.revision += 1
        self.analysis_key = None
        self.last_result = result

        self.progress.hide()
        self.apply_button.setEnabled(True)

        self.status_label.setText(
            "Cleaning completed successfully."
        )

        self.analyze_recommendations()
        self.analysis_key = (
            self.source_token,
            self.revision,
        )

        self.update_preview()
        self.update_result()
        self.export_button.setEnabled(True)

        self.clear_selections()

    def on_cleaning_failed(self, error, worker):
        self.progress.hide()
        self.apply_button.setEnabled(True)

        self.status_label.setText(
            "Cleaning failed."
        )

        show_message(
            self,
            "Cleaning Error",
            error,
            "error",
        )

    def update_preview(self):
        if self.working_df is None:
            return

        self.fill_table(
            self.preview_table,
            self.working_df.head(20),
        )

    def update_result(self):
        if self.last_result is None:
            self.result_label.setText(
                "No cleaning operation has been completed yet."
            )
            return

        operations = ", ".join(
            self.last_result["operations"]
        )

        self.result_label.setText(
            f"Completed operations: {operations}\n"
            f"Total changes: {self.last_result['count']:,}"
        )

        logs = pd.DataFrame(self.last_result["logs"])
        self.fill_table(self.log_table, logs)

    def export_dataset(self):
        if self.working_df is None or self.revision == 0:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Cleaned Dataset",
            "cleaned_data.xlsx",
            "Excel Files (*.xlsx)",
        )

        if not file_path:
            return

        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            self.working_df.to_excel(
                file_path,
                index=False,
                sheet_name="Cleaned Data",
                engine="openpyxl",
            )

            show_message(
                self,
                "Export Complete",
                "Cleaned dataset exported successfully.",
                "success",
            )

        except Exception as error:
            show_message(
                self,
                "Export Error",
                str(error),
                "error",
            )

    def apply_style(self):
        self.setStyleSheet(DATA_CLEANING_STYLE_1)
        self.container.setStyleSheet(DATA_CLEANING_STYLE_1)
        self.container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
