from pathlib import Path
import unittest


WORKFLOW_PATH = (
    Path(__file__).resolve().parents[1]
    / ".github"
    / "workflows"
    / "real-image-detector.yml"
)


class DetectorWorkflowSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = WORKFLOW_PATH.read_text(encoding="utf-8")

    def test_training_requires_explicit_confirmation_on_main(self):
        self.assertIn("default: false", self.workflow)
        self.assertIn("type: boolean", self.workflow)
        self.assertIn(
            "if: github.ref == 'refs/heads/main' && inputs.confirm_training == true",
            self.workflow,
        )
        self.assertIn("ref: main", self.workflow)

    def test_workflow_uses_bounded_verified_archive_and_safe_extractor(self):
        self.assertIn("--max-filesize 450000000", self.workflow)
        self.assertIn("sha256sum --check", self.workflow)
        self.assertIn("python -m training.extract_traffic_signs_raw", self.workflow)
        self.assertIn("--max-total-bytes 2000000000", self.workflow)
        self.assertIn("--max-file-bytes 100000000", self.workflow)
        self.assertIn("--max-files 20000", self.workflow)
        self.assertNotIn("extractall(", self.workflow)

    def test_training_dependencies_are_pinned(self):
        self.assertIn('"torch==2.6.0"', self.workflow)
        self.assertIn('"torchvision==0.21.0"', self.workflow)
        self.assertIn('"Pillow==11.3.0"', self.workflow)

    def test_artifact_pattern_excludes_model_checkpoints(self):
        self.assertIn("artifacts/sign_detector/*.json", self.workflow)
        self.assertNotIn("*.pth", self.workflow)
        self.assertNotIn("*.pt", self.workflow)


if __name__ == "__main__":
    unittest.main()
