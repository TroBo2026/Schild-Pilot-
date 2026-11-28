import unittest

from training.prepare_traffic_signs_raw import (
    MAX_IMAGE_PIXELS,
    validate_image_dimensions,
    yolo_to_coco,
)


class TrafficSignsRawConversionTests(unittest.TestCase):
    def test_converts_normal_box(self):
        category, box = yolo_to_coco("0 0.5 0.5 0.2 0.4", 200, 100)
        self.assertEqual(category, 1)
        self.assertEqual(box, [80.0, 30.0, 40.0, 40.0])

    def test_clips_box_crossing_left_and_top_edges(self):
        category, box = yolo_to_coco("1 0.05 0.05 0.2 0.2", 100, 100)
        self.assertEqual(category, 2)
        self.assertEqual(box, [0.0, 0.0, 15.0, 15.0])

    def test_rejects_fully_outside_box(self):
        with self.assertRaises(ValueError):
            yolo_to_coco("0 1.2 0.5 0.1 0.1", 100, 100)

    def test_rejects_unknown_class(self):
        with self.assertRaises(ValueError):
            yolo_to_coco("2 0.5 0.5 0.2 0.2", 100, 100)

    def test_accepts_dimensions_at_pixel_limit(self):
        width, height = validate_image_dimensions(8000, 5000, "valid.jpg")
        self.assertEqual(width * height, MAX_IMAGE_PIXELS)

    def test_rejects_dimensions_above_pixel_limit(self):
        with self.assertRaisesRegex(ValueError, "überschreitet das Limit"):
            validate_image_dimensions(8001, 5000, "too-large.jpg")

    def test_rejects_zero_or_negative_dimensions(self):
        for dimensions in ((0, 100), (100, 0), (-1, 100)):
            with self.subTest(dimensions=dimensions):
                with self.assertRaisesRegex(ValueError, "Ungültige Bildmaße"):
                    validate_image_dimensions(*dimensions, "invalid.jpg")

    def test_rejects_boolean_dimensions(self):
        with self.assertRaisesRegex(ValueError, "Ungültige Bildmaße"):
            validate_image_dimensions(True, 100, "invalid.jpg")


if __name__ == "__main__":
    unittest.main()
