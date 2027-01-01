from PySide6.QtWidgets import QComboBox, QDoubleSpinBox


class WheelPassthroughComboBox(QComboBox):
    """Prevent page scrolling from changing a combo-box selection."""

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()


class WheelPassthroughDoubleSpinBox(QDoubleSpinBox):
    """Prevent page scrolling from changing numeric input values."""

    def wheelEvent(self, event):
        event.ignore()
