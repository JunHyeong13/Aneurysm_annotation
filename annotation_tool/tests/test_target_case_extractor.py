import unittest

from core.target_case_extractor import (
    build_vessel_list,
    format_case_id,
    normalize_direction,
    row_to_record,
)


class TargetCaseExtractorTests(unittest.TestCase):
    def test_format_case_id_zero_pads(self):
        self.assertEqual(format_case_id("3"), "JBA_0003")
        self.assertEqual(format_case_id(178), "JBA_0178")

    def test_normalize_direction(self):
        self.assertEqual(normalize_direction("Rt"), "R-")
        self.assertEqual(normalize_direction("LT"), "L-")
        self.assertEqual(normalize_direction(" lt "), "L-")
        self.assertEqual(normalize_direction(""), "")

    def test_build_vessel_list_preserves_source_labels_and_deduplicates(self):
        row = {
            "location1_1": " MCA (M1B) ",
            "direction1_1": "Rt",
            "location1_2": "PcoA",
            "direction1_2": "Lt",
            "location1_3": "MCA (M1B)",
            "direction1_3": "Rt",
        }
        self.assertEqual(
            build_vessel_list(row, [("location1_1", "direction1_1"), ("location1_2", "direction1_2"), ("location1_3", "direction1_3")]),
            "R-MCA(M1B)|L-PcoA",
        )

    def test_build_vessel_list_uses_requested_achoa_spelling(self):
        row = {
            "location1_1": "AchoA",
            "direction1_1": "Lt",
        }
        self.assertEqual(
            build_vessel_list(row, [("location1_1", "direction1_1")]),
            "L-AChoA",
        )

    def test_row_to_record_keeps_one_sided_rows(self):
        row = {
            "ID": 178,
            "location1_1": "AcoA",
            "direction1_1": "Lt",
            "location1_2": "",
            "direction1_2": "",
            "location1_3": "",
            "direction1_3": "",
            "location2_1": "",
            "direction2_1": "",
            "location2_2": "",
            "direction2_2": "",
        }
        self.assertEqual(
            row_to_record(row),
            {
                "case_id": "JBA_0178",
                "report_vessels": "L-AcoA",
                "matched_locations": "",
            },
        )

    def test_row_to_record_skips_rows_without_locations(self):
        row = {
            "ID": 5,
            "location1_1": "",
            "direction1_1": "",
            "location1_2": "",
            "direction1_2": "",
            "location1_3": "",
            "direction1_3": "",
            "location2_1": "",
            "direction2_1": "",
            "location2_2": "",
            "direction2_2": "",
        }
        self.assertIsNone(row_to_record(row))


if __name__ == "__main__":
    unittest.main()
