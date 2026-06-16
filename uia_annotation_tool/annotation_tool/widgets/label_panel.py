"""레이블 팔레트 + 활성 레이블 선택 dock widget."""

from __future__ import annotations

from qtpy.QtCore import Qt, Signal
from qtpy.QtGui import QColor, QFont, QPalette
from qtpy.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.label_config import LABEL_CONFIG, label_color_hex


class LabelButton(QPushButton):
    def __init__(self, label_id: int, parent=None):
        cfg = LABEL_CONFIG[label_id]
        super().__init__(f"[{label_id}] {cfg['name']}", parent)
        self.label_id = label_id
        hex_color = label_color_hex(label_id)
        self.setCheckable(True)
        self.setStyleSheet(
            f"QPushButton {{"
            f"  background-color: {hex_color}22;"
            f"  border: 2px solid {hex_color};"
            f"  border-radius: 4px;"
            f"  color: white;"
            f"  padding: 4px 6px;"
            f"  text-align: left;"
            f"}}"
            f"QPushButton:checked {{"
            f"  background-color: {hex_color}88;"
            f"  border: 3px solid {hex_color};"
            f"  font-weight: bold;"
            f"}}"
        )


class LabelPanelWidget(QWidget):
    label_selected = Signal(int)  # label_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        title = QLabel("레이블 선택")
        title.setAlignment(Qt.AlignCenter)
        f = QFont()
        f.setBold(True)
        title.setFont(f)
        layout.addWidget(title)

        hint = QLabel("단축키: 숫자 1-9 (0=background)")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color: #888; font-size: 10px;")
        layout.addWidget(hint)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        inner = QWidget()
        grid = QGridLayout(inner)
        grid.setSpacing(3)

        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        self.buttons: dict[int, LabelButton] = {}

        for idx, label_id in enumerate(sorted(LABEL_CONFIG.keys())):
            btn = LabelButton(label_id)
            self.buttons[label_id] = btn
            self.button_group.addButton(btn, label_id)
            grid.addWidget(btn, idx, 0)

        self.button_group.idClicked.connect(self._on_label_clicked)

        scroll.setWidget(inner)
        layout.addWidget(scroll)

        # 활성 레이블 표시
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        layout.addWidget(sep)

        self.active_label = QLabel("활성 레이블: —")
        self.active_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.active_label)

        # 기본 선택: label 1 (vessel)
        if 1 in self.buttons:
            self.buttons[1].setChecked(True)
            self._on_label_clicked(1)

    def _on_label_clicked(self, label_id: int):
        from core.label_config import LABEL_CONFIG, label_color_hex
        name = LABEL_CONFIG.get(label_id, {}).get("name", str(label_id))
        hex_c = label_color_hex(label_id)
        self.active_label.setText(f"활성 레이블: [{label_id}] {name}")
        self.active_label.setStyleSheet(
            f"color: {hex_c}; font-weight: bold; font-size: 12px;"
        )
        self.label_selected.emit(label_id)

    def set_active_label(self, label_id: int):
        if label_id in self.buttons:
            self.buttons[label_id].setChecked(True)
            self._on_label_clicked(label_id)
