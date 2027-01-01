from PySide6.QtCore import QThread, Signal

from engines.issue_detector import detect_issues
from engines.recommender import generate_recommendations

class IssueDetectionWorker(QThread):
    finished_analysis = Signal(object, object)
    failed = Signal(str)

    def __init__(self, dataframe):
        super().__init__()
        self.dataframe = dataframe

    def run(self):
        try:
            issues = detect_issues(self.dataframe)
            recommendations = generate_recommendations(
                self.dataframe
            )

            self.finished_analysis.emit(
                issues,
                recommendations
            )

        except Exception as error:
            self.failed.emit(str(error))
