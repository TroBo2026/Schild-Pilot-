import json
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path

from PIL import Image

from training.preview_detection_annotations import (
    _render_preview,
    generate_annotation_preview,
)


class DetectionAnnotationPreviewTests(unittest.TestCase):
    def _make_dataset(self, root: Path, count: int = 3) -> None:
        split_dir = root / "val"
        image_dir = split_dir / "images"
        image_dir.mkdir(parents=True)
        images = []
        annotations = []
        for index in range(count):
            filename = f"scene_{index}.jpg"
            Image.new("RGB", (64, 48), (index * 30, 80, 120)).save(image_dir / filename)
            images.append({
                "id": index + 1,
                "file_name": filename,
                "width": 64,
                "height": 48,
            })
            annotations.append({
                "id": index + 1,
                "image_id": index + 1,
                "category_id": 1,
                "bbox": [8, 7, 24, 18],
            })
        payload = {
            "images": images,
            "annotations": annotations,
            "categories": [{"id": 1, "name": "Speed <limit>"}],
        }
        (split_dir / "annotations.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )

    def test_creates_offline_previews_and_escapes_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            output = Path(tmp) / "preview"
            self._make_dataset(root, count=2)
            report = generate_annotation_preview(root, output, sample_count=2)

            self.assertEqual(report["generated_preview_count"], 2)
            self.assertTrue((output / "preview_001.jpg").is_file())
            self.assertTrue((output / "preview_002.jpg").is_file())
            self.assertTrue((output / "report.json").is_file())
            page = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn("&lt;limit&gt;", page)
            self.assertNotIn("<limit>", page)
            self.assertNotIn("https://", page)

    def test_sample_is_reproducible_for_same_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            self._make_dataset(root, count=5)
            first = generate_annotation_preview(
                root, Path(tmp) / "first", sample_count=2, seed=17
            )
            second = generate_annotation_preview(
                root, Path(tmp) / "second", sample_count=2, seed=17
            )
            self.assertEqual(
                [item["image_id"] for item in first["images"]],
                [item["image_id"] for item in second["images"]],
            )

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            self._make_dataset(root, count=1)
            annotation_path = root / "val" / "annotations.json"
            data = json.loads(annotation_path.read_text(encoding="utf-8"))
            data["images"][0]["file_name"] = "../outside.jpg"
            annotation_path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsicherer Bildpfad"):
                generate_annotation_preview(root, Path(tmp) / "preview")

    def test_rejects_box_outside_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            self._make_dataset(root, count=1)
            annotation_path = root / "val" / "annotations.json"
            data = json.loads(annotation_path.read_text(encoding="utf-8"))
            data["annotations"][0]["bbox"] = [50, 40, 20, 20]
            annotation_path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Bounding Box"):
                generate_annotation_preview(root, Path(tmp) / "preview")

    def test_rejects_image_dimension_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            self._make_dataset(root, count=1)
            annotation_path = root / "val" / "annotations.json"
            data = json.loads(annotation_path.read_text(encoding="utf-8"))
            data["images"][0]["width"] = 80
            annotation_path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Bildmaße stimmen nicht"):
                generate_annotation_preview(root, Path(tmp) / "preview")

    def test_rejects_declared_image_dimensions_above_shared_pixel_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            self._make_dataset(root, count=1)
            annotation_path = root / "val" / "annotations.json"
            data = json.loads(annotation_path.read_text(encoding="utf-8"))
            data["images"][0]["width"] = 8000
            data["images"][0]["height"] = 5001
            annotation_path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "40,000,000 Pixeln"):
                generate_annotation_preview(root, Path(tmp) / "preview")

    def test_rejects_actual_image_dimensions_before_decoding(self):
        opened = MagicMock()
        opened.size = (8000, 5001)
        context = MagicMock()
        context.__enter__.return_value = opened
        context.__exit__.return_value = False

        with patch(
            "training.preview_detection_annotations.Image.open",
            return_value=context,
        ):
            with self.assertRaisesRegex(ValueError, "40,000,000 Pixeln"):
                _render_preview(
                    Path("oversized.jpg"),
                    Path("preview.jpg"),
                    8000,
                    5001,
                    [],
                    {},
                    1600,
                )

        opened.convert.assert_not_called()


    def test_sampling_prefers_rare_category_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            split_dir = root / "val"
            image_dir = split_dir / "images"
            image_dir.mkdir(parents=True)
            images = []
            annotations = []
            for image_id in range(1, 4):
                filename = f"scene_{image_id}.jpg"
                Image.new("RGB", (64, 48), (30, image_id * 30, 120)).save(
                    image_dir / filename
                )
                images.append({
                    "id": image_id,
                    "file_name": filename,
                    "width": 64,
                    "height": 48,
                })
                annotations.append({
                    "id": image_id,
                    "image_id": image_id,
                    "category_id": 1 if image_id < 3 else 2,
                    "bbox": [8, 7, 24, 18],
                })
            payload = {
                "images": images,
                "annotations": annotations,
                "categories": [
                    {"id": 1, "name": "common"},
                    {"id": 2, "name": "rare"},
                ],
            }
            (split_dir / "annotations.json").write_text(
                json.dumps(payload), encoding="utf-8"
            )

            report = generate_annotation_preview(
                root, Path(tmp) / "preview", sample_count=2, seed=17
            )
            sampled_ids = {item["image_id"] for item in report["images"]}
            self.assertIn(3, sampled_ids, "The only image with the rare category should be selected.")
            self.assertEqual(report["sampled_categories"], ["common", "rare"])
            self.assertIn("inverse-frequency category coverage", report["sampling_strategy"])

    def test_report_exposes_full_split_and_sample_category_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            split_dir = root / "val"
            image_dir = split_dir / "images"
            image_dir.mkdir(parents=True)
            images = []
            annotations = []
            for image_id in range(1, 4):
                filename = f"coverage_{image_id}.jpg"
                Image.new("RGB", (64, 48), (20, image_id * 40, 100)).save(
                    image_dir / filename
                )
                images.append({
                    "id": image_id,
                    "file_name": filename,
                    "width": 64,
                    "height": 48,
                })
                annotations.append({
                    "id": image_id,
                    "image_id": image_id,
                    "category_id": 1 if image_id < 3 else 2,
                    "bbox": [8, 7, 24, 18],
                })

            payload = {
                "images": images,
                "annotations": annotations,
                "categories": [
                    {"id": 1, "name": "common"},
                    {"id": 2, "name": "rare"},
                ],
            }
            (split_dir / "annotations.json").write_text(
                json.dumps(payload), encoding="utf-8"
            )

            output = Path(tmp) / "preview"
            report = generate_annotation_preview(
                root, output, sample_count=1, seed=17
            )
            coverage = {
                item["name"]: item for item in report["category_coverage"]
            }

            self.assertEqual(report["annotated_image_count_in_split"], 3)
            self.assertEqual(report["sampled_image_fraction"], 0.3333)
            self.assertEqual(report["category_count_in_split"], 2)
            self.assertEqual(report["category_count_in_sample"], 1)
            self.assertEqual(report["uncovered_categories"], ["common"])
            self.assertEqual(coverage["common"]["split_image_count"], 2)
            self.assertEqual(coverage["common"]["sample_image_count"], 0)
            self.assertEqual(coverage["common"]["split_annotation_count"], 2)
            self.assertEqual(coverage["rare"]["split_image_count"], 1)
            self.assertEqual(coverage["rare"]["sample_image_count"], 1)
            self.assertEqual(coverage["rare"]["image_coverage"], 1.0)

            saved_report = json.loads(
                (output / "report.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                saved_report["uncovered_categories"], ["common"]
            )

if __name__ == "__main__":
    unittest.main()
