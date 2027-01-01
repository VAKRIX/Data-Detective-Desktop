from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QSizePolicy


def create_section(parent_layout, title, description=None, *, object_name="section", margins=None, spacing=12, expanding=False):
    frame = QFrame()
    frame.setObjectName(object_name)
    frame.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    if expanding:
        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    layout = QVBoxLayout(frame)
    if margins is not None:
        layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    heading = QLabel(title)
    heading.setObjectName("sectionTitle")
    if expanding:
        heading.setWordWrap(True)
    layout.addWidget(heading)
    if description:
        subtitle = QLabel(description)
        subtitle.setObjectName("sectionDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
    parent_layout.addWidget(frame)
    return frame, layout
