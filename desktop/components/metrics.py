"""Reusable metric-card construction for desktop pages."""

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QSizePolicy


def create_metric_card(
    title,
    value,
    *,
    object_name="metricCard",
    title_object_name="metricTitle",
    value_object_name="metricValue",
    margins=None,
    spacing=None,
    minimum_width=None,
    expanding=False,
    wrap_title=False,
    wrap_value=False,
):
    """Create a metric card and return ``(frame, value_label)``.

    Optional layout and sizing arguments let each page preserve its existing
    presentation while sharing the repeated widget construction.
    """
    frame = QFrame()
    if object_name:
        frame.setObjectName(object_name)
    if minimum_width is not None:
        frame.setMinimumWidth(minimum_width)
    if expanding:
        frame.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )

    layout = QVBoxLayout(frame)
    if margins is not None:
        layout.setContentsMargins(*margins)
    if spacing is not None:
        layout.setSpacing(spacing)

    title_label = QLabel(title)
    if title_object_name:
        title_label.setObjectName(title_object_name)
    title_label.setWordWrap(wrap_title)

    value_label = QLabel(str(value))
    if value_object_name:
        value_label.setObjectName(value_object_name)
    value_label.setWordWrap(wrap_value)

    layout.addWidget(title_label)
    layout.addWidget(value_label)
    frame.value_label = value_label
    return frame, value_label
