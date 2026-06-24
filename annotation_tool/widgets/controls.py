"""Save / navigation / layer visibility dock widget."""

from __future__ import annotations

from qtpy.QtCore import Qt, Signal
from qtpy.QtGui import QFont
from qtpy.QtWidgets import (
    QCheckBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ControlsWidget(QWidget):
    save_clicked = Signal()
    done_clicked = Signal()
    prev_clicked = Signal()
    next_clicked = Signal()
    reset_clicked = Signal()
    layer_toggled = Signal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        self.case_label = QLabel("Case: -")
        self.case_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        self.case_label.setFont(font)
        layout.addWidget(self.case_label)

        self.status_label = QLabel("Status: -")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.HLine)
        layout.addWidget(sep1)

        nav_row = QHBoxLayout()
        self.btn_prev = QPushButton("Prev (P)")
        self.btn_next = QPushButton("Next (N)")
        self.btn_prev.clicked.connect(self.prev_clicked)
        self.btn_next.clicked.connect(self.next_clicked)
        nav_row.addWidget(self.btn_prev)
        nav_row.addWidget(self.btn_next)
        layout.addLayout(nav_row)

        self.btn_save = QPushButton("Save (S)")
        self.btn_save.setStyleSheet(
            "QPushButton { background-color: #1565C0; color: white; "
            "font-weight: bold; padding: 8px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #1976D2; }"
        )
        self.btn_save.clicked.connect(self.save_clicked)
        layout.addWidget(self.btn_save)

        self.btn_done = QPushButton("Done + Next (D)")
        self.btn_done.setStyleSheet(
            "QPushButton { background-color: #2E7D32; color: white; "
            "font-weight: bold; padding: 8px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #388E3C; }"
        )
        self.btn_done.clicked.connect(self.done_clicked)
        layout.addWidget(self.btn_done)

        self.btn_reset = QPushButton("Reset GT")
        self.btn_reset.setStyleSheet(
            "QPushButton { background-color: #B71C1C; color: white; "
            "padding: 6px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #C62828; }"
        )
        self.btn_reset.clicked.connect(self.reset_clicked)
        layout.addWidget(self.btn_reset)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        layout.addWidget(sep2)

        layer_box = QGroupBox("Layers")
        layer_layout = QVBoxLayout(layer_box)
        self.layer_checks: dict[str, QCheckBox] = {}
        layers = [
            ("image", "Source Image", True),
            ("full_seg", "Full Seg (Reference)", True),
            ("uia_mask", "UIA Mask (Reference)", True),
            ("vessel", "Vessel (Reference)", False),
            ("gt", "GT Label (Editable)", True),
        ]
        for key, label, default in layers:
            chk = QCheckBox(label)
            chk.setChecked(default)
            chk.stateChanged.connect(lambda state, k=key: self.layer_toggled.emit(k, bool(state)))
            layer_layout.addWidget(chk)
            self.layer_checks[key] = chk
        layout.addWidget(layer_box)

        layout.addStretch()

        hint = QLabel("S=Save  D=Done+Next  N=Next  P=Prev\nNumber keys select label")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color: #666; font-size: 10px;")
        layout.addWidget(hint)

    def update_case_info(self, case_id: str, status: str, index: int, total: int):
        self.case_label.setText(f"Case: {case_id} ({index + 1}/{total})")
        color = {"done": "#4CAF50", "saved": "#FF9800", "pending": "#9E9E9E"}.get(status, "#FFF")
        icon = {"done": "Done", "saved": "Saved", "pending": "Pending"}.get(status, status)
        self.status_label.setText(f"Status: {icon}")
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")

    def set_layer_visible(self, key: str, visible: bool):
        if key in self.layer_checks:
            self.layer_checks[key].setChecked(visible)

    def set_segmentation_availability(self, availability: dict[str, bool]):
        for key in ("full_seg", "uia_mask", "vessel"):
            chk = self.layer_checks.get(key)
            if chk is None:
                continue
            enabled = availability.get(key, False)
            chk.setEnabled(enabled)
            if not enabled:
                chk.setChecked(False)
