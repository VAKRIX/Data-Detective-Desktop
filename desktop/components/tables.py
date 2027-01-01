import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem


class WheelPassthroughTable(QTableWidget):
    def wheelEvent(self, event):
        event.ignore()


class DataTable(WheelPassthroughTable):
    pass


class ScrollableTable(WheelPassthroughTable):
    pass


def fill_dataframe_table(table, dataframe, *, list_separator=None, stringify_sets=True, min_height=110, row_height=36, empty_if_none=True, resize_columns=True):
    if dataframe is None or not isinstance(dataframe, pd.DataFrame) or (empty_if_none and dataframe.empty):
        table.clear()
        table.setRowCount(0)
        table.setColumnCount(0)
        return

    table.clear()
    table.setRowCount(len(dataframe))
    table.setColumnCount(len(dataframe.columns))
    table.setHorizontalHeaderLabels([str(column) for column in dataframe.columns])

    for row_index, row in enumerate(dataframe.itertuples(index=False, name=None)):
        for column_index, value in enumerate(row):
            if isinstance(value, (list, tuple)) and list_separator is not None:
                value = list_separator.join(map(str, value))
            elif isinstance(value, (dict, set)):
                value = str(value) if stringify_sets else value
            try:
                if pd.isna(value):
                    value = ""
            except (TypeError, ValueError):
                pass
            item = QTableWidgetItem(str(value))
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            table.setItem(row_index, column_index, item)

    if resize_columns:
        table.resizeColumnsToContents()
        for column_index in range(table.columnCount()):
            if table.columnWidth(column_index) < 110:
                table.setColumnWidth(column_index, 110)

    table.setMinimumHeight(min(max(min_height, (len(dataframe) + 1) * row_height), 500))
