"""케이스 목록 + 진행 상황을 보여주는 Qt dock widget."""

from __future__ import annotations

from qtpy.QtCore import Qt, Signal
from qtpy.QtGui import QColor, QFont
from qtpy.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core import progress_tracker as pt

STATUS_ICON = {"done": "✓", "saved": "◑", "pending": "○"}
STATUS_COLOR = {
    "done":    QColor("#4CAF50"),
    "saved":   QColor("#FF9800"),
    "pending": QColor("#9E9E9E"),
}


class CaseBrowserWidget(QWidget):
    case_selected = Signal(str)  # case_id

    def __init__(self, cases: list[str], parent=None):
        super().__init__(parent)
        self.cases = cases
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # 진행 통계
        self.stats_label = QLabel()
        self.stats_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setBold(True)
        self.stats_label.setFont(font)
        layout.addWidget(self.stats_label)

        # 검색 필드
        search_row = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("케이스 검색...")
        self.search_box.textChanged.connect(self._filter)
        search_row.addWidget(self.search_box)
        layout.addLayout(search_row)

        # 필터 체크박스
        filter_row = QHBoxLayout()
        self.chk_pending = QCheckBox("미완료")
        self.chk_saved   = QCheckBox("저장됨")
        self.chk_done    = QCheckBox("완료")
        for chk in (self.chk_pending, self.chk_saved, self.chk_done):
            chk.setChecked(True)
            chk.stateChanged.connect(self._filter)
            filter_row.addWidget(chk)
        layout.addLayout(filter_row)

        # 케이스 목록
        self.list_widget = QListWidget()
        self.list_widget.setFont(QFont("Monospace", 9))
        self.list_widget.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self.list_widget)

        # 케이스 선택 버튼
        btn_load = QPushButton("케이스 열기 (Enter)")
        btn_load.clicked.connect(self._on_load_click)
        layout.addWidget(btn_load)

        self.list_widget.keyPressEvent = self._list_key_press

    def _list_key_press(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._on_load_click()
        else:
            QListWidget.keyPressEvent(self.list_widget, event)

    def refresh(self):
        """진행 상황 다시 읽어서 목록 갱신."""
        self.statuses = pt.get_all_statuses(self.cases)
        self._filter()
        self._update_stats()

    def _update_stats(self):
        s = pt.stats(self.cases)
        self.stats_label.setText(
            f"전체 {s['total']}  ✓완료 {s['done']}  ◑저장 {s['saved']}  ○미완료 {s['pending']}"
        )

    def _filter(self):
        text = self.search_box.text().strip().lower()
        show_pending = self.chk_pending.isChecked()
        show_saved   = self.chk_saved.isChecked()
        show_done    = self.chk_done.isChecked()

        self.list_widget.clear()
        for case_id in self.cases:
            if text and text not in case_id.lower():
                continue
            status = self.statuses.get(case_id, "pending")
            if status == "pending" and not show_pending:
                continue
            if status == "saved" and not show_saved:
                continue
            if status == "done" and not show_done:
                continue

            icon = STATUS_ICON.get(status, "○")
            item = QListWidgetItem(f"{icon}  {case_id}")
            item.setData(Qt.UserRole, case_id)
            item.setForeground(STATUS_COLOR.get(status, QColor("#FFFFFF")))
            self.list_widget.addItem(item)

    def _on_double_click(self, item: QListWidgetItem):
        case_id = item.data(Qt.UserRole)
        if case_id:
            self.case_selected.emit(case_id)

    def _on_load_click(self):
        items = self.list_widget.selectedItems()
        if items:
            case_id = items[0].data(Qt.UserRole)
            if case_id:
                self.case_selected.emit(case_id)

    def select_case(self, case_id: str):
        """외부에서 특정 케이스를 선택 상태로 만들기."""
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.UserRole) == case_id:
                self.list_widget.setCurrentItem(item)
                self.list_widget.scrollToItem(item)
                break

    def current_case(self) -> str | None:
        items = self.list_widget.selectedItems()
        if items:
            return items[0].data(Qt.UserRole)
        return None
