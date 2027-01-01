from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class AppMessageDialog(QDialog):
    LEVELS = {
        "success": ("✓", "#22C55E", "#123524"),
        "warning": ("!", "#F59E0B", "#3B2B12"),
        "error": ("×", "#F87171", "#3B1D24"),
        "info": ("i", "#60A5FA", "#172D49"),
    }

    def __init__(self, parent, title, message, level="info"):
        super().__init__(parent)
        symbol, accent, badge_background = self.LEVELS.get(
            level, self.LEVELS["info"]
        )
        self.setWindowTitle(title)
        application = QApplication.instance()
        if application is not None:
            self.setWindowIcon(application.windowIcon())
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setMinimumWidth(430)
        self.setMaximumWidth(560)
        self.setObjectName("appMessageDialog")

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(18)

        content = QHBoxLayout()
        content.setSpacing(16)

        badge = QLabel(symbol)
        badge.setObjectName("messageBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedSize(46, 46)
        badge.setStyleSheet(
            f"background-color: {badge_background}; color: {accent};"
            "border-radius: 23px; font-size: 25px; font-weight: 700;"
        )
        content.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(6)

        heading = QLabel(title)
        heading.setObjectName("messageTitle")
        heading.setWordWrap(True)

        detail = QLabel(str(message))
        detail.setObjectName("messageText")
        detail.setWordWrap(True)

        text_layout.addWidget(heading)
        text_layout.addWidget(detail)
        content.addLayout(text_layout, 1)
        root.addLayout(content)

        footer = QHBoxLayout()
        footer.addStretch()

        ok_button = QPushButton("OK")
        ok_button.setObjectName("messageButton")
        ok_button.setDefault(True)
        ok_button.setMinimumWidth(92)
        ok_button.clicked.connect(self.accept)
        footer.addWidget(ok_button)
        root.addLayout(footer)

        self.setStyleSheet("""
            QDialog#appMessageDialog {
                background-color: #1F2937;
                border: 1px solid #374151;
            }
            QLabel#messageTitle {
                color: #F9FAFB;
                font-size: 16px;
                font-weight: 700;
            }
            QLabel#messageText {
                color: #D1D5DB;
                font-size: 13px;
            }
            QPushButton#messageButton {
                background-color: #2563EB;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 9px 18px;
                font-weight: 600;
            }
            QPushButton#messageButton:hover {
                background-color: #1D4ED8;
            }
            QPushButton#messageButton:pressed {
                background-color: #1E40AF;
            }
        """)


def show_message(parent, title, message, level="info"):
    dialog = AppMessageDialog(parent, title, message, level)
    return dialog.exec()
