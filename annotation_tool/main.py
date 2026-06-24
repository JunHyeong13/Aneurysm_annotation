"""UIA annotation tool entry point."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import napari
import numpy as np
from napari.utils.notifications import show_info, show_warning

from core import data_loader as dl
from core import progress_tracker as pt
from core.label_config import get_napari_colormap
from widgets.case_browser import CaseBrowserWidget
from widgets.controls import ControlsWidget
from widgets.label_panel import LabelPanelWidget


def sync_label_edit_dimensions(layer, ndisplay: int):
    layer.n_edit_dimensions = 3 if int(ndisplay) == 3 else 2


def configure_label_3d_color(layer):
    layer.blending = "translucent_no_depth"


class AnnotationApp:
    def __init__(self):
        self.cases = dl.list_cases()
        if not self.cases:
            raise RuntimeError("No cases found.")

        self.current_case_id: str | None = None
        self.current_ref_img = None
        self._layer_refs: dict[str, napari.layers.Layer] = {}

        self.viewer = napari.Viewer(title="UIA Annotation Tool")
        self.browser = CaseBrowserWidget(self.cases)
        self.label_panel = LabelPanelWidget()
        self.controls = ControlsWidget()

        self.viewer.window.add_dock_widget(self.browser, name="Case List", area="left")
        self.viewer.window.add_dock_widget(self.label_panel, name="Label Palette", area="right")
        self.viewer.window.add_dock_widget(self.controls, name="Controls", area="right")

        self.browser.case_selected.connect(self._load_case)
        self.label_panel.label_selected.connect(self._set_active_label)
        self.controls.save_clicked.connect(self._save)
        self.controls.done_clicked.connect(self._done)
        self.controls.prev_clicked.connect(self._prev)
        self.controls.next_clicked.connect(self._next)
        self.controls.reset_clicked.connect(self._reset_gt)
        self.controls.layer_toggled.connect(self._toggle_layer)
        self.viewer.dims.events.ndisplay.connect(self._sync_gt_edit_dimensions)

        self.viewer.bind_key("s", lambda v: self._save())
        self.viewer.bind_key("d", lambda v: self._done())
        self.viewer.bind_key("n", lambda v: self._next())
        self.viewer.bind_key("p", lambda v: self._prev())
        for i in range(10):
            self.viewer.bind_key(str(i), lambda v, x=i: self._shortcut_label(x))

        last = pt.get_last_case()
        start_case = last if (last and last in self.cases) else self.cases[0]
        self._load_case(start_case)
        self.browser.select_case(start_case)

    def _load_case(self, case_id: str):
        if case_id == self.current_case_id:
            return

        if self.current_case_id is not None:
            self._auto_save_if_dirty()

        self.current_case_id = case_id
        self.viewer.layers.clear()
        self._layer_refs = {}

        show_info(f"Loading: {case_id}")

        arr, ref_img = dl.load_image(case_id)
        self.current_ref_img = ref_img
        self._layer_refs["image"] = self.viewer.add_image(
            arr,
            name="Source Image",
            colormap="gray",
            scale=dl.get_voxel_spacing(ref_img),
            contrast_limits=[arr.min(), arr.max()],
        )

        cmap = get_napari_colormap()
        layer_scale = dl.get_voxel_spacing(ref_img)
        seg_available = dl.has_segmentation(case_id)
        self.controls.set_segmentation_availability(seg_available)
        self._add_segmentation_layers(case_id, cmap, seg_available, layer_scale)

        existing_gt = dl.load_gt(case_id)
        gt_data = existing_gt if existing_gt is not None else np.zeros(arr.shape, dtype=np.uint8)
        gt_layer = self.viewer.add_labels(
            gt_data,
            name="GT Label (Editable)",
            opacity=0.55,
            colormap=cmap,
            scale=layer_scale,
        )
        configure_label_3d_color(gt_layer)
        gt_layer.editable = True
        self._layer_refs["gt"] = gt_layer
        sync_label_edit_dimensions(gt_layer, self.viewer.dims.ndisplay)
        self.viewer.layers.selection.active = gt_layer

        self._set_active_label(self._get_current_label_id())
        self.viewer.dims.ndisplay = 2

        idx = self.cases.index(case_id)
        status = pt.get_status(case_id)
        self.controls.update_case_info(case_id, status, idx, len(self.cases))
        self.browser.refresh()
        self.browser.select_case(case_id)

        show_info(f"Loaded: {case_id}")

    def _add_segmentation_layers(self, case_id: str, cmap, seg_available: dict[str, bool], layer_scale):
        if seg_available["full_seg"]:
            layer = self.viewer.add_labels(
                dl.load_seg(case_id, "full_seg"),
                name="Full Seg (Reference)",
                opacity=0.4,
                colormap=cmap,
                scale=layer_scale,
            )
            configure_label_3d_color(layer)
            layer.editable = False
            self._layer_refs["full_seg"] = layer

        if seg_available["uia_mask"]:
            layer = self.viewer.add_labels(
                dl.load_seg(case_id, "uia_mask"),
                name="UIA Mask (Reference)",
                opacity=0.45,
                colormap={0: (0, 0, 0, 0), 1: (1.0, 1.0, 0.0, 0.6)},
                scale=layer_scale,
            )
            configure_label_3d_color(layer)
            layer.editable = False
            self._layer_refs["uia_mask"] = layer

        if seg_available["vessel"]:
            layer = self.viewer.add_labels(
                dl.load_seg(case_id, "vessel"),
                name="Vessel (Reference)",
                opacity=0.3,
                colormap={0: (0, 0, 0, 0), 1: (1.0, 0.3, 0.3, 0.5)},
                scale=layer_scale,
                visible=False,
            )
            configure_label_3d_color(layer)
            layer.editable = False
            self._layer_refs["vessel"] = layer

    def _set_active_label(self, label_id: int):
        gt = self._layer_refs.get("gt")
        if gt is not None:
            gt.selected_label = label_id

    def _get_current_label_id(self) -> int:
        return self.label_panel.button_group.checkedId() or 1

    def _shortcut_label(self, num: int):
        self.label_panel.set_active_label(num)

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
        show_info(f"Saved: {out.name}")

    def _done(self):
        if self.current_case_id is None:
            return
        arr = self._get_gt_array()
        if arr is None:
            return
        dl.save_gt(self.current_case_id, arr, self.current_ref_img)
        pt.mark_done(self.current_case_id)
        self._refresh_status()
        show_info(f"Done: {self.current_case_id}")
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
        gt.data = np.zeros(np.asarray(gt.data).shape, dtype=np.uint8)
        show_warning(f"GT reset: {self.current_case_id}")

    def _auto_save_if_dirty(self):
        arr = self._get_gt_array()
        if arr is None or arr.max() == 0:
            return
        dl.save_gt(self.current_case_id, arr, self.current_ref_img)
        if pt.get_status(self.current_case_id) == "pending":
            pt.mark_saved(self.current_case_id)

    def _toggle_layer(self, key: str, visible: bool):
        layer = self._layer_refs.get(key)
        if layer is not None:
            layer.visible = visible

    def _sync_gt_edit_dimensions(self, event=None):
        gt = self._layer_refs.get("gt")
        if gt is not None:
            sync_label_edit_dimensions(gt, self.viewer.dims.ndisplay)

    def _refresh_status(self):
        if self.current_case_id is None:
            return
        idx = self.cases.index(self.current_case_id)
        status = pt.get_status(self.current_case_id)
        self.controls.update_case_info(self.current_case_id, status, idx, len(self.cases))
        self.browser.refresh()


def main():
    AnnotationApp()
    napari.run()


if __name__ == "__main__":
    main()
