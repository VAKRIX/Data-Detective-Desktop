from PySide6.QtCore import QThread, Signal

from engines.profiler import profile_dataset

class ProfileWorker(QThread):
    finished_profile = Signal(object)
    failed = Signal(str)

    def __init__(self, dataframe, date_format):
        super().__init__()
        self.dataframe = dataframe
        self.date_format = date_format

    def run(self):
        try:
            result = profile_dataset(
                self.dataframe,
                date_format=self.date_format,
                version=2
            )
            self.finished_profile.emit(result)
        except Exception as error:
            self.failed.emit(str(error))
