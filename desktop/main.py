
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from desktop.resources.paths import asset_path
from desktop.windows.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Data Detective")
    app.setWindowIcon(QIcon(str(asset_path("data_detective_icon.ico"))))

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
