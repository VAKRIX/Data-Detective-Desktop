from PySide6.QtCore import QThread, Signal

from engines.validator import validate_dataset

class ValidationWorker(QThread):

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, df, rules):
        super().__init__()

        self.df = df.copy(deep=False)
        self.rules = [rule.copy() for rule in rules]

    def run(self):

        try:
            results = validate_dataset(
                self.df,
                self.rules
            )

            self.finished.emit(results)

        except Exception as error:
            self.failed.emit(str(error))
