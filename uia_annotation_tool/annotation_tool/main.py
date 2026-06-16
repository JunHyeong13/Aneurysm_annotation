"""
UIA Annotation Tool — napari 기반 GT 레이블 생성 도구.

실행:
    cd /data000/jhcho_JLK_UIA/annotation_tool
    python main.py
"""

from __future__ import annotations

import sys
import os

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import napari
from napari.utils.notifications import show_info, show_warning
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QMessageBox

from core import data_loader as dl
from core import progress_tracker as pt
from core.label_config import LABEL_CONFIG, get_napari_colormap
from widgets.case_browser import CaseBrowserWidget
from widgets.label_panel import LabelPanelWidget
from widgets.controls import ControlsWidget


class AnnotationApp:
    def __init__(self):
        self.cases = dl.list_cases()
        if not self.cases:
            raise RuntimeError("케이스를 찾을 수 없습니다.")

        self.current_case_id: str | None = None
        self.current_ref_img = None   # nibabel NIfTI1Image (affine 참조용)

        # napari 뷰어 생성
        self.viewer = napari.Viewer(title="UIA Annotation Tool")

        # 위젯 생성
        self.browser  = CaseBrowserWidget(self.cases)
        self.label_panel = LabelPanelWidget()
        self.controls = ControlsWidget()

        # dock에 추가
        self.viewer.window.add_dock_widget(
            self.browser, name="케이스 목록", area="left"
        )
        self.viewer.window.add_dock_widget(
            self.label_panel, name="레이블 팔레트", area="right"
        )
        self.viewer.window.add_dock_widget(
            self.controls, name="컨트롤", area="right"
        )

        # 시그널 연결
        self.browser.case_selected.connect(self._load_case)
        self.label_panel.label_selected.connect(self._set_active_label)
        self.controls.save_clicked.connect(self._save)
        self.controls.done_clicked.connect(self._done)
        self.controls.prev_clicked.connect(self._prev)
        self.controls.next_clicked.connect(self._next)
        self.controls.reset_clicked.connect(self._reset_gt)
        self.controls.layer_toggled.connect(self._toggle_layer)

        # 단축키 등록
        self.viewer.bind_key("s", lambda v: self._save())
        self.viewer.bind_key("d", lambda v: self._done())
        self.viewer.bind_key("n", lambda v: self._next())
        self.viewer.bind_key("p", lambda v: self._prev())
        for i in range(10):
            self.viewer.bind_key(str(i), lambda v, x=i: self._shortcut_label(x))

        # 첫 케이스 로드
        last = pt.get_last_case()
        start_case = last if (last and last in self.cases) else self.cases[0]
        self._load_case(start_case)
        self.browser.select_case(start_case)

    # ------------------------------------------------------------------ #
    #  케이스 로드                                                          #
    # ------------------------------------------------------------------ #

    def _load_case(self, case_id: str):
        if case_id == self.current_case_id:
            return

        # 이전 케이스가 있으면 GT 자동 저장
        if self.current_case_id is not None:
            self._auto_save_if_dirty()

        self.current_case_id = case_id
        self.viewer.layers.clear()
        self._layer_refs: dict[str, napari.layers.Layer] = {}

        show_info(f"로딩: {case_id} …")

        # 1) 원본 이미지
        arr, ref_img = dl.load_image(case_id)
        self.current_ref_img = ref_img
        img_layer = self.viewer.add_image(
            arr,
            name="원본 이미지",
            colormap="gray",
            contrast_limits=[arr.min(), arr.max()],
        )
        self._layer_refs["image"] = img_layer

        # 2) 참고용 세그멘테이션 (편집 불가)
        cmap = get_napari_colormap()
        try:
            full_seg = dl.load_seg(case_id, "full_seg")
            l = self.viewer.add_labels(
                full_seg, name="Full Seg (참고)", opacity=0.4,
                color=cmap,
            )
            l.editable = False
            self._layer_refs["full_seg"] = l
        except Exception:
            pass

        try:
            uia_mask = dl.load_seg(case_id, "uia_mask")
            l = self.viewer.add_labels(
                uia_mask, name="UIA Mask (참고)", opacity=0.45,
                color={0: (0,0,0,0), 1: (1.0, 1.0, 0.0, 0.6)},
            )
            l.editable = False
            self._layer_refs["uia_mask"] = l
        except Exception:
            pass

        try:
            vessel = dl.load_seg(case_id, "vessel")
            l = self.viewer.add_labels(
                vessel, name="Vessel (참고)", opacity=0.3,
                color={0: (0,0,0,0), 1: (1.0, 0.3, 0.3, 0.5)},
                visible=False,
            )
            l.editable = False
            self._layer_refs["vessel"] = l
        except Exception:
            pass

        # 3) 편집 가능한 GT 레이블 레이어
        existing_gt = dl.load_gt(case_id)
        gt_data = existing_gt if existing_gt is not None else np.zeros(arr.shape, dtype=np.uint8)
        gt_layer = self.viewer.add_labels(
            gt_data, name="GT 레이블 (편집)", opacity=0.55,
            color=cmap,
        )
        gt_layer.editable = True
        self._layer_refs["gt"] = gt_layer
        self.viewer.layers.selection.active = gt_layer

        # 활성 레이블 동기화
        self._set_active_label(self._get_current_label_id())

        # 3-plane 뷰
        self.viewer.dims.ndisplay = 2

        # 컨트롤 정보 업데이트
        idx = self.cases.index(case_id)
        status = pt.get_status(case_id)
        self.controls.update_case_info(case_id, status, idx, len(self.cases))
        self.browser.refresh()
        self.browser.select_case(case_id)

        show_info(f"로드 완료: {case_id}")

    # ------------------------------------------------------------------ #
    #  레이블 선택                                                          #
    # ------------------------------------------------------------------ #

    def _set_active_label(self, label_id: int):
        gt = self._layer_refs.get("gt")
        if gt is not None:
            gt.selected_label = label_id

    def _get_current_label_id(self) -> int:
        return self.label_panel.button_group.checkedId() or 1

    def _shortcut_label(self, num: int):
        self.label_panel.set_active_label(num)

    # ------------------------------------------------------------------ #
    #  저장 / 완료 / 네비게이션                                             #
    # ------------------------------------------------------------------ #

    def _get_gt_array(self) -> np.ndarray | None:
        gt = self._layer_refs.get("gt")
        if gt is None:
            return None
        return np.asarray(gt.data).astype(np.uint8)

    def _save(self):
        if self.current_case_id is None:
            return
        arr = self._get_gt_array()
        if arr is None:
            return
        out = dl.save_gt(self.current_case_id, arr, self.current_ref_img)
        pt.mark_saved(self.current_case_id)
        self._refresh_status()
        show_info(f"저장 완료: {out.name}")

    def _done(self):
        if self.current_case_id is None:
            return
        arr = self._get_gt_array()
        if arr is None:
            return
        dl.save_gt(self.current_case_id, arr, self.current_ref_img)
        pt.mark_done(self.current_case_id)
        self._refresh_status()
        show_info(f"완료 마킹: {self.current_case_id}")
        self._next()

    def _prev(self):
        if self.current_case_id is None:
            return
        idx = self.cases.index(self.current_case_id)
        if idx > 0:
            self._load_case(self.cases[idx - 1])

    def _next(self):
        if self.current_case_id is None:
            return
        idx = self.cases.index(self.current_case_id)
        if idx < len(self.cases) - 1:
            self._load_case(self.cases[idx + 1])

    def _reset_gt(self):
        if self.current_case_id is None:
            return
        gt = self._layer_refs.get("gt")
        if gt is None:
            return
        shape = np.asarray(gt.data).shape
        gt.data = np.zeros(shape, dtype=np.uint8)
        show_warning(f"GT 레이블 초기화됨: {self.current_case_id}")

    def _auto_save_if_dirty(self):
        """케이스 전환 시 현재 GT를 자동 저장."""
        arr = self._get_gt_array()
        if arr is None or arr.max() == 0:
            return
        dl.save_gt(self.current_case_id, arr, self.current_ref_img)
        if pt.get_status(self.current_case_id) == "pending":
            pt.mark_saved(self.current_case_id)

    # ------------------------------------------------------------------ #
    #  레이어 토글                                                          #
    # ------------------------------------------------------------------ #

    def _toggle_layer(self, key: str, visible: bool):
        layer = self._layer_refs.get(key)
        if layer is not None:
            layer.visible = visible

    # ------------------------------------------------------------------ #
    #  UI 상태 갱신                                                         #
    # ------------------------------------------------------------------ #

    def _refresh_status(self):
        if self.current_case_id is None:
            return
        idx = self.cases.index(self.current_case_id)
        status = pt.get_status(self.current_case_id)
        self.controls.update_case_info(self.current_case_id, status, idx, len(self.cases))
        self.browser.refresh()


def main():
    app = AnnotationApp()
    napari.run()


if __name__ == "__main__":
    main()
