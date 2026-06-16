"""NIfTI 로드 / 저장 유틸리티. 경로는 config.json 에서 읽음."""

from __future__ import annotations

import json
from pathlib import Path

import nibabel as nib
import numpy as np

# config.json 은 프로젝트 루트(main.py 와 같은 디렉터리)에 위치
_CONFIG_PATH = Path(__file__).parent.parent / "config.json"


def _load_config() -> dict:
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _paths():
    cfg = _load_config()
    base = Path(__file__).parent.parent  # annotation_tool/
    input_dir = Path(cfg["input_dir"])
    seg_dir   = Path(cfg["seg_dir"])
    anno_dir  = Path(cfg["anno_dir"])
    if not anno_dir.is_absolute():
        anno_dir = (base / anno_dir).resolve()
    return input_dir, seg_dir, anno_dir


def list_cases() -> list[str]:
    """seg_dir 아래 JBA_XXXX 형태 케이스 ID 정렬 목록."""
    _, seg_dir, _ = _paths()
    cases = sorted(
        d.name for d in seg_dir.iterdir()
        if d.is_dir() and d.name.startswith("JBA_")
    )
    return cases


def input_path(case_id: str) -> Path:
    input_dir, _, _ = _paths()
    return input_dir / f"{case_id}_0000.nii.gz"


def seg_paths(case_id: str) -> dict[str, Path]:
    _, seg_dir, _ = _paths()
    d = seg_dir / case_id
    return {
        "full_seg":  d / "full_seg_img.nii.gz",
        "uia_mask":  d / "pseudo_uia_mask_pls.nii.gz",
        "vessel":    d / "vessel_mask_pls.nii.gz",
    }


def gt_path(case_id: str) -> Path:
    _, _, anno_dir = _paths()
    return anno_dir / case_id / "gt_label.nii.gz"


def load_image(case_id: str) -> tuple[np.ndarray, nib.Nifti1Image]:
    img = nib.load(input_path(case_id))
    arr = img.get_fdata(dtype=np.float32)
    return arr, img


def load_seg(case_id: str, key: str) -> np.ndarray:
    paths = seg_paths(case_id)
    img = nib.load(paths[key])
    return img.get_fdata().astype(np.uint8)


def load_gt(case_id: str) -> np.ndarray | None:
    p = gt_path(case_id)
    if not p.exists():
        return None
    return nib.load(p).get_fdata().astype(np.uint8)


def save_gt(case_id: str, label_array: np.ndarray, ref_img: nib.Nifti1Image) -> Path:
    out = gt_path(case_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    new_img = nib.Nifti1Image(
        label_array.astype(np.uint8),
        affine=ref_img.affine,
        header=ref_img.header,
    )
    new_img.header.set_data_dtype(np.uint8)
    nib.save(new_img, str(out))
    return out
