import tempfile
import unittest
from pathlib import Path

import nibabel as nib
import numpy as np

from core import data_loader as dl


class DataLoaderTests(unittest.TestCase):
    def test_discover_input_cases_finds_nifti_and_dicom_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "JBA_0003_0000.nii.gz").write_bytes(b"x")
            dicom_dir = root / "0006"
            dicom_dir.mkdir()
            (dicom_dir / "0001.dcm").write_bytes(b"x")
            (root / "empty").mkdir()

            self.assertEqual(dl.discover_input_cases(root), ["0006", "JBA_0003"])

    def test_resolve_case_input_path_prefers_dicom_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dicom_dir = root / "0006"
            dicom_dir.mkdir()
            (dicom_dir / "0001.dcm").write_bytes(b"x")

            self.assertEqual(dl.resolve_case_input_path(root, "0006"), dicom_dir)

    def test_resolve_case_input_path_uses_nifti_name_for_jba_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nii = root / "JBA_0003_0000.nii.gz"
            nii.write_bytes(b"x")

            self.assertEqual(dl.resolve_case_input_path(root, "JBA_0003"), nii)

    def test_has_segmentation_flags_missing_case_as_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            seg_root = Path(tmp)
            self.assertEqual(
                dl.has_segmentation("0003", seg_root),
                {"full_seg": False, "uia_mask": False, "vessel": False},
            )

    def test_get_voxel_spacing_returns_header_zooms(self):
        img = nib.Nifti1Image(np.zeros((2, 3, 4), dtype=np.float32), np.diag([0.2051, 0.2051, 0.5, 1.0]))
        spacing = dl.get_voxel_spacing(img)
        self.assertAlmostEqual(spacing[0], 0.2051)
        self.assertAlmostEqual(spacing[1], 0.2051)
        self.assertAlmostEqual(spacing[2], 0.5)

    def test_build_dicom_nifti_stacks_slices_as_zyx_for_axial_view(self):
        slices = [
            np.full((2, 3), 1, dtype=np.float32),
            np.full((2, 3), 2, dtype=np.float32),
            np.full((2, 3), 3, dtype=np.float32),
        ]
        arr, img = dl.build_dicom_nifti(slices, (0.5, 0.5), 1.2)
        self.assertEqual(arr.shape, (3, 2, 3))
        self.assertTrue(np.all(arr[0] == 1))
        self.assertTrue(np.all(arr[2] == 3))
        spacing = dl.get_voxel_spacing(img)
        self.assertAlmostEqual(spacing[0], 1.2)
        self.assertAlmostEqual(spacing[1], 0.5)
        self.assertAlmostEqual(spacing[2], 0.5)

if __name__ == "__main__":
    unittest.main()
