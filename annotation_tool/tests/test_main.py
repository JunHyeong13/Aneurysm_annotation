import unittest

from main import configure_label_3d_color, sync_label_edit_dimensions


class FakeLayer:
    pass


class MainTests(unittest.TestCase):
    def test_configure_label_3d_color_uses_no_depth_blending(self):
        layer = FakeLayer()
        configure_label_3d_color(layer)
        self.assertEqual(layer.blending, "translucent_no_depth")

    def test_sync_label_edit_dimensions_tracks_viewer_display_mode(self):
        layer = FakeLayer()
        sync_label_edit_dimensions(layer, 2)
        self.assertEqual(layer.n_edit_dimensions, 2)

        sync_label_edit_dimensions(layer, 3)
        self.assertEqual(layer.n_edit_dimensions, 3)


if __name__ == "__main__":
    unittest.main()
