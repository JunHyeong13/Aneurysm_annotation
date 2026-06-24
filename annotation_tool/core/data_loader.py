"""NIfTI/DICOM loading helpers driven by config.json."""

from __future__ import annotations

import json
from pathlib import Path

import nibabel as nib
import numpy as np

_CONFIG_PATH = Path(__file__).parent.parent / "config.json"


def _load_config() -> dict:
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _paths():
    cfg = _load_config()
    base = Path(__file__).parent.parent
    input_dir = Path(cfg["input_dir"])
    seg_dir = Path(cfg["seg_dir"])
    anno_dir = Path(cfg["anno_dir"])
    if not anno_dir.is_absolute():
        anno_dir = (base / anno_dir).resolve()
    return input_dir, seg_dir, anno_dir


def discover_input_cases(input_dir: Path) -> list[str]:
    if not input_dir.exists():
        return []
    cases: set[str] = set()
    for path in input_dir.iterdir():
        if path.is_file() and path.name.endswith("_0000.nii.gz"):
            cases.add(path.name[:-len("_0000.nii.gz")])
        elif path.is_dir() and any(child.is_file() and child.suffix.lower() == ".dcm" for child in path.iterdir()):
            cases.add(path.name)
    return sorted(cases)


def resolve_case_input_path(input_dir: Path, case_id: str) -> Path:
    dicom_dir = input_dir / case_id
    if dicom_dir.is_dir():
        return dicom_dir
    return input_dir / f"{case_id}_0000.nii.gz"


def list_cases() -> list[str]:
    input_dir, seg_dir, _ = _paths()
    cases: set[str] = set()
    if seg_dir.exists():
        cases.update(
            d.name for d in seg_dir.iterdir()
            if d.is_dir() and (d.name.startswith("JBA_") or d.name.isdigit())
        )
    cases.update(discover_input_cases(input_dir))
    return sorted(cases)


def input_path(case_id: str) -> Path:
    input_dir, _, _ = _paths()
    return resolve_case_input_path(input_dir, case_id)


def seg_paths(case_id: str) -> dict[str, Path]:
    _, seg_dir, _ = _paths()
    d = seg_dir / case_id
    return {
        "full_seg": d / "full_seg_img.nii.gz",
        "uia_mask": d / "pseudo_uia_mask_pls.nii.gz",
        "vessel": d / "vessel_mask_pls.nii.gz",
    }


def has_segmentation(case_id: str, seg_dir: Path | None = None) -> dict[str, bool]:
    if seg_dir is None:
        paths = seg_paths(case_id)
    else:
        d = seg_dir / case_id
        paths = {
            "full_seg": d / "full_seg_img.nii.gz",
            "uia_mask": d / "pseudo_uia_mask_pls.nii.gz",
            "vessel": d / "vessel_mask_pls.nii.gz",
        }
    return {key: path.exists() for key, path in paths.items()}


def gt_path(case_id: str) -> Path:
    _, _, anno_dir = _paths()
    return anno_dir / case_id / "gt_label.nii.gz"


def load_image(case_id: str) -> tuple[np.ndarray, nib.Nifti1Image]:
    source = input_path(case_id)
    if source.is_dir():
        return _load_dicom_series(source)
    img = nib.load(source)
    arr = img.get_fdata(dtype=np.float32)
    return arr, img


def get_voxel_spacing(proxy: nib.Nifti1Image) -> tuple[float, float, float]:
    x, y, z = proxy.header.get_zooms()[:3]
    return float(x), float(y), float(z)


def build_dicom_nifti(
    slices: list[np.ndarray], pixel_spacing: tuple[float, float], spacing_z: float
) -> tuple[np.ndarray, nib.Nifti1Image]:
    arr = np.stack(slices, axis=0).astype(np.float32)
    affine = np.diag([float(spacing_z), float(pixel_spacing[0]), float(pixel_spacing[1]), 1.0])
    return arr, nib.Nifti1Image(arr, affine)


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


def _load_dicom_series(series_dir: Path) -> tuple[np.ndarray, nib.Nifti1Image]:
    import pydicom

    slices = [
        pydicom.dcmread(str(path))
        for path in sorted(series_dir.iterdir())
        if path.is_file() and path.suffix.lower() == ".dcm"
    ]
    if not slices:
        raise FileNotFoundError(f"No DICOM files found in {series_dir}")

    def sort_key(ds):
        if getattr(ds, "InstanceNumber", None) is not None:
            return (0, float(ds.InstanceNumber))
        if getattr(ds, "ImagePositionPatient", None):
            return (1, float(ds.ImagePositionPatient[2]))
        return (2, str(getattr(ds, "SOPInstanceUID", "")))

    slices.sort(key=sort_key)

    volume = []
    for ds in slices:
        pixels = ds.pixel_array.astype(np.float32)
        slope = float(getattr(ds, "RescaleSlope", 1.0) or 1.0)
        intercept = float(getattr(ds, "RescaleIntercept", 0.0) or 0.0)
        volume.append(pixels * slope + intercept)

    first = slices[0]
    spacing_xy = getattr(first, "PixelSpacing", [1.0, 1.0])
    spacing_z = getattr(first, "SpacingBetweenSlices", None) or getattr(first, "SliceThickness", None) or 1.0
    return build_dicom_nifti(volume, (float(spacing_xy[0]), float(spacing_xy[1])), float(spacing_z))
