from PySide6.QtCore import QThread, Signal

from engines.cleaner import remove_duplicates, fill_missing_values, standardize_text, convert_data_types, fix_date_formats, handle_outliers

class CleaningWorker(QThread):
    finished_cleaning = Signal(object)
    failed = Signal(str)

    def __init__(self, dataframe, operations, configs):
        super().__init__()
        self.dataframe = dataframe
        self.operations = operations
        self.configs = configs

    def run(self):
        try:
            result_df = self.dataframe.copy(deep=True)
            total_changes = 0
            logs = []

            for operation in self.operations:
                config = self.configs[operation]
                columns = config["columns"]
                options = config["options"]

                if operation == "Remove Duplicate Rows":
                    result_df, count = remove_duplicates(result_df)

                    details = [{
                        "Operation": operation,
                        "Column": "Entire dataset",
                        "Changes": count,
                        "Filled Value": "-",
                        "Reason": "Removed exact duplicate rows.",
                    }]

                elif operation == "Fill Missing Values":
                    result_df, count, details = fill_missing_values(
                        result_df,
                        columns=columns,
                        numeric_only=False,
                        methods=options.get("methods", {}),
                        custom_values=options.get("custom_values", {}),
                    )

                elif operation == "Standardize Text Values":
                    result_df, count, details = standardize_text(
                        result_df,
                        columns=columns,
                        return_details=True,
                    )

                elif operation == "Convert Data Types":
                    result_df, count, details = convert_data_types(
                        result_df,
                        columns,
                        options["target_type"],
                    )

                elif operation == "Fix Date Formats":
                    result_df, count, details = fix_date_formats(
                        result_df,
                        columns,
                        dayfirst=options["dayfirst"],
                    )

                elif operation == "Handle Outliers":
                    result_df, count, details = handle_outliers(
                        result_df,
                        columns,
                        method="IQR",
                        treatment=options["outlier_treatment"],
                    )

                else:
                    raise ValueError(
                        f"Unknown cleaning operation: {operation}"
                    )

                total_changes += count

                if not details:
                    details = [{
                        "Operation": operation,
                        "Column": "-",
                        "Changes": 0,
                        "Filled Value": "-",
                        "Reason": "No applicable changes were found.",
                    }]

                logs.extend(details)

            self.finished_cleaning.emit({
                "dataframe": result_df,
                "operations": self.operations,
                "count": total_changes,
                "logs": logs,
            })

        except Exception as error:
            self.failed.emit(str(error))
