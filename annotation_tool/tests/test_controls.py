import unittest

from qtpy.QtWidgets import QApplication

from widgets.controls import ControlsWidget


class ControlsWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_set_segmentation_availability_disables_missing_layers(self):
        widget = ControlsWidget()
        widget.set_segmentation_availability(
            {"full_seg": False, "uia_mask": True, "vessel": False}
        )
        self.assertFalse(widget.layer_checks["full_seg"].isEnabled())
        self.assertTrue(widget.layer_checks["uia_mask"].isEnabled())
        self.assertFalse(widget.layer_checks["vessel"].isEnabled())

    def test_mip_checkbox_does_not_exist(self):
        widget = ControlsWidget()
        self.assertNotIn("mip", widget.layer_checks)


if __name__ == "__main__":
    unittest.main()
