
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QLayout,
)

from desktop.styles.pages import HOME_STYLE_1


class HomePage(QWidget):

    def __init__(self, main_window):
        super().__init__()

        self.main_window = main_window

        self.setup_ui()
        self.refresh()

    def setup_ui(self):

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(18)
        layout.setContentsMargins(20, 10, 20, 24)

        hero = QFrame()
        hero.setObjectName("hero")
        hero.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(32, 30, 32, 30)
        hero_layout.setSpacing(12)
        hero_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        title = QLabel("Welcome to Data Detective")
        title.setObjectName("heroTitle")
        title.setWordWrap(True)
        title.setMinimumSize(0, 0)
        title.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        description = QLabel(
            "Your Personal Data Quality Platform"
        )
        description.setObjectName("heroDescription")
        description.setWordWrap(True)
        description.setMinimumSize(0, 0)
        description.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        description.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        subtitle = QLabel(
            "Explore, analyze, clean, and validate your datasets "
            "with a complete data quality workflow."
        )
        subtitle.setObjectName("heroSubtitle")
        subtitle.setWordWrap(True)
        subtitle.setMinimumSize(0, 0)
        subtitle.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        hero_layout.addWidget(title)
        hero_layout.addWidget(description)
        hero_layout.addWidget(subtitle)

        self.upload_button = QPushButton("Upload Dataset")
        self.upload_button.setObjectName("uploadButton")
        self.upload_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.upload_button.setFixedWidth(170)
        self.upload_button.setMinimumHeight(48)
        self.upload_button.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Minimum,
        )
        self.upload_button.clicked.connect(self.main_window.upload_dataset)
        hero_layout.addSpacing(6)
        hero_layout.addWidget(
            self.upload_button,
            0,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )

        layout.addWidget(hero)

        status_title = QLabel("Current Dataset")
        status_title.setObjectName("sectionTitle")

        layout.addWidget(status_title)

        self.status_card = QFrame()
        self.status_card.setObjectName("statusCard")

        status_layout = QVBoxLayout(self.status_card)
        status_layout.setContentsMargins(22, 18, 22, 18)
        status_layout.setSpacing(10)

        self.file_name_label = QLabel("No dataset uploaded")
        self.file_name_label.setObjectName("fileName")
        self.file_name_label.setWordWrap(True)

        self.dataset_details_label = QLabel(
            "Upload a CSV or Excel file to get started."
        )
        self.dataset_details_label.setObjectName("datasetDetails")
        self.dataset_details_label.setWordWrap(True)

        status_layout.addWidget(self.file_name_label)
        status_layout.addWidget(self.dataset_details_label)

        layout.addWidget(self.status_card)

        layout.addStretch()

        scroll.setWidget(container)
        outer_layout.addWidget(scroll)

        self.setStyleSheet(HOME_STYLE_1)

    def refresh(self):

        if self.main_window.current_df is None:
            self.file_name_label.setText("No dataset uploaded")
            self.dataset_details_label.setText(
                "Upload a CSV or Excel file to get started."
            )
            return

        df = self.main_window.current_df
        file_name = self.main_window.current_file

        self.file_name_label.setText(
            Path(file_name).name if file_name else "Dataset loaded"
        )

        self.dataset_details_label.setText(
            f"{len(df):,} rows  |  {len(df.columns):,} columns"
        )
