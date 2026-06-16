"""Save / Done / Prev / Next 버튼 + 케이스 정보 dock widget."""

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
    save_clicked    = Signal()
    done_clicked    = Signal()
    prev_clicked    = Signal()
    next_clicked    = Signal()
    reset_clicked   = Signal()
    layer_toggled   = Signal(str, bool)   # (layer_key, visible)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        # 현재 케이스 정보
        self.case_label = QLabel("케이스: —")
        self.case_label.setAlignment(Qt.AlignCenter)
        f = QFont()
        f.setPointSize(11)
        f.setBold(True)
        self.case_label.setFont(f)
        layout.addWidget(self.case_label)

        self.status_label = QLabel("상태: —")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        sep1 = QFrame(); sep1.setFrameShape(QFrame.HLine)
        layout.addWidget(sep1)

        # 네비게이션
        nav_row = QHBoxLayout()
        self.btn_prev = QPushButton("◀ 이전 (P)")
        self.btn_next = QPushButton("다음 (N) ▶")
        self.btn_prev.clicked.connect(self.prev_clicked)
        self.btn_next.clicked.connect(self.next_clicked)
        nav_row.addWidget(self.btn_prev)
        nav_row.addWidget(self.btn_next)
        layout.addLayout(nav_row)

        # 저장 / 완료
        self.btn_save = QPushButton("💾  저장  (S)")
        self.btn_save.setStyleSheet(
            "QPushButton { background-color: #1565C0; color: white; "
            "font-weight: bold; padding: 8px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #1976D2; }"
        )
        self.btn_save.clicked.connect(self.save_clicked)
        layout.addWidget(self.btn_save)

        self.btn_done = QPushButton("✓  완료 + 다음  (D)")
        self.btn_done.setStyleSheet(
            "QPushButton { background-color: #2E7D32; color: white; "
            "font-weight: bold; padding: 8px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #388E3C; }"
        )
        self.btn_done.clicked.connect(self.done_clicked)
        layout.addWidget(self.btn_done)

        self.btn_reset = QPushButton("↺  GT 초기화")
        self.btn_reset.setStyleSheet(
            "QPushButton { background-color: #B71C1C; color: white; "
            "padding: 6px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #C62828; }"
        )
        self.btn_reset.clicked.connect(self.reset_clicked)
        layout.addWidget(self.btn_reset)

        sep2 = QFrame(); sep2.setFrameShape(QFrame.HLine)
        layout.addWidget(sep2)

        # 레이어 토글
        layer_box = QGroupBox("레이어 표시")
        layer_layout = QVBoxLayout(layer_box)
        self.layer_checks: dict[str, QCheckBox] = {}
        layers = [
            ("image",    "원본 이미지",   True),
            ("full_seg", "Full Seg (참고)", True),
            ("uia_mask", "UIA Mask (참고)", True),
            ("vessel",   "Vessel (참고)",   False),
            ("gt",       "GT 레이블 (편집)", True),
        ]
        for key, label, default in layers:
            chk = QCheckBox(label)
            chk.setChecked(default)
            chk.stateChanged.connect(lambda state, k=key: self.layer_toggled.emit(k, bool(state)))
            layer_layout.addWidget(chk)
            self.layer_checks[key] = chk
        layout.addWidget(layer_box)

        layout.addStretch()

        # 단축키 안내
        hint = QLabel("S=저장  D=완료+다음  N=다음  P=이전\n숫자키=레이블 선택")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color: #666; font-size: 10px;")
        layout.addWidget(hint)

    def update_case_info(self, case_id: str, status: str, index: int, total: int):
        self.case_label.setText(f"케이스: {case_id}  ({index+1}/{total})")
        color = {"done": "#4CAF50", "saved": "#FF9800", "pending": "#9E9E9E"}.get(status, "#FFF")
        icon  = {"done": "✓ 완료", "saved": "◑ 저장됨", "pending": "○ 미완료"}.get(status, status)
        self.status_label.setText(f"상태: {icon}")
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")

    def set_layer_visible(self, key: str, visible: bool):
        if key in self.layer_checks:
            self.layer_checks[key].setChecked(visible)
