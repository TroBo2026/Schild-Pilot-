import unittest

from training.detection_metrics import box_iou, evaluate_thresholds


class DetectionMetricsTests(unittest.TestCase):
    def test_iou_for_identical_boxes(self):
        self.assertEqual(box_iou([0, 0, 10, 10], [0, 0, 10, 10]), 1.0)

    def test_iou_for_half_overlap(self):
        self.assertAlmostEqual(box_iou([0, 0, 10, 10], [5, 0, 15, 10]), 1 / 3)

    def test_one_prediction_matches_one_ground_truth(self):
        result = evaluate_thresholds(
            [[{"box": [0, 0, 10, 10], "label": 1, "score": 0.9}]],
            [[{"box": [0, 0, 10, 10], "label": 1}]],
            score_thresholds=[0.5],
        )["best"]
        self.assertEqual((result["true_positives"], result["false_positives"],
                          result["false_negatives"]), (1, 0, 0))
        self.assertEqual(result["f1"], 1.0)

    def test_class_mismatch_is_false_positive_and_false_negative(self):
        result = evaluate_thresholds(
            [[{"box": [0, 0, 10, 10], "label": 2, "score": 0.9}]],
            [[{"box": [0, 0, 10, 10], "label": 1}]],
            score_thresholds=[0.5],
        )["best"]
        self.assertEqual((result["true_positives"], result["false_positives"],
                          result["false_negatives"]), (0, 1, 1))

    def test_ground_truth_can_only_be_matched_once(self):
        result = evaluate_thresholds(
            [[
                {"box": [0, 0, 10, 10], "label": 1, "score": 0.9},
                {"box": [0, 0, 10, 10], "label": 1, "score": 0.8},
            ]],
            [[{"box": [0, 0, 10, 10], "label": 1}]],
            score_thresholds=[0.5],
        )["best"]
        self.assertEqual((result["true_positives"], result["false_positives"],
                          result["false_negatives"]), (1, 1, 0))

    def test_maximum_matching_avoids_greedy_assignment_trap(self):
        # Prediction 1 qualifies for both truths and prefers A by IoU.
        # Prediction 2 qualifies only for A. Greedy matching gets one TP;
        # maximum-cardinality matching reassigns prediction 1 to B and gets two.
        result = evaluate_thresholds(
            [[
                {"box": [2, 0, 12, 10], "label": 1, "score": 0.9},
                {"box": [0, 0, 10, 10], "label": 1, "score": 0.8},
            ]],
            [[
                {"box": [0, 0, 10, 10], "label": 1},
                {"box": [4, 0, 14, 10], "label": 1},
            ]],
            score_thresholds=[0.5],
            iou_threshold=0.5,
        )["best"]
        self.assertEqual((result["true_positives"], result["false_positives"],
                          result["false_negatives"]), (2, 0, 0))

    def test_validation_sweep_selects_best_operating_point(self):
        predictions = [
            [
                {"box": [0, 0, 10, 10], "label": 1, "score": 0.9},
                {"box": [20, 20, 30, 30], "label": 1, "score": 0.2},
            ],
            [{"box": [0, 0, 10, 10], "label": 1, "score": 0.4}],
        ]
        ground_truth = [
            [{"box": [0, 0, 10, 10], "label": 1}],
            [{"box": [0, 0, 10, 10], "label": 1}],
        ]
        result = evaluate_thresholds(
            predictions, ground_truth, score_thresholds=[0.1, 0.3, 0.5]
        )
        self.assertEqual(result["best"]["score_threshold"], 0.3)
        self.assertEqual(result["best"]["f1"], 1.0)

    def test_rejects_invalid_boxes_and_thresholds(self):
        with self.assertRaises(ValueError):
            box_iou([0, 0, 0, 1], [0, 0, 1, 1])
        with self.assertRaises(ValueError):
            evaluate_thresholds([[]], [[]], score_thresholds=[1.1])
        with self.assertRaises(ValueError):
            evaluate_thresholds([[]], [[]], score_thresholds=[])

    def test_rejects_non_numeric_box_coordinates(self):
        for coordinate in (True, "1", None, float("inf")):
            with self.subTest(coordinate=coordinate):
                with self.assertRaises(ValueError):
                    box_iou([0, 0, coordinate, 1], [0, 0, 1, 1])

    def test_rejects_zero_or_invalid_iou_threshold(self):
        for threshold in (0.0, -0.1, 1.01, float("nan"), True, "0.5"):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    evaluate_thresholds([[]], [[]], iou_threshold=threshold)

    def test_rejects_fractional_boolean_and_negative_class_ids(self):
        invalid_ids = (1.5, True, "1", -1)
        for label in invalid_ids:
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    evaluate_thresholds(
                        [[{"box": [0, 0, 10, 10], "label": label, "score": 0.9}]],
                        [[{"box": [0, 0, 10, 10], "label": 1}]],
                        score_thresholds=[0.5],
                    )
                with self.assertRaises(ValueError):
                    evaluate_thresholds(
                        [[{"box": [0, 0, 10, 10], "label": 1, "score": 0.9}]],
                        [[{"box": [0, 0, 10, 10], "label": label}]],
                        score_thresholds=[0.5],
                    )

    def test_rejects_boolean_and_string_scores(self):
        for score in (True, "0.9"):
            with self.subTest(score=score):
                with self.assertRaises(ValueError):
                    evaluate_thresholds(
                        [[{"box": [0, 0, 10, 10], "label": 1, "score": score}]],
                        [[{"box": [0, 0, 10, 10], "label": 1}]],
                    )

    def test_rejects_non_numeric_score_thresholds(self):
        for threshold in (True, "0.5", None):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    evaluate_thresholds([[]], [[]], score_thresholds=[threshold])


if __name__ == "__main__":
    unittest.main()
