"""Reusable PySide6 components shared by desktop pages."""

from .metrics import create_metric_card
from .inputs import WheelPassthroughComboBox, WheelPassthroughDoubleSpinBox
from .sections import create_section
from .tables import (
    DataTable,
    ScrollableTable,
    WheelPassthroughTable,
    fill_dataframe_table,
)

__all__ = [
    "DataTable",
    "ScrollableTable",
    "WheelPassthroughTable",
    "create_metric_card",
    "WheelPassthroughComboBox",
    "WheelPassthroughDoubleSpinBox",
    "create_section",
    "fill_dataframe_table",
]

from .dialogs import AppMessageDialog, show_message
