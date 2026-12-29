"""Tests for ManifestIO.py. Run: py -m unittest -v test_manifest_io.py"""
import json
import tempfile
import unittest
from pathlib import Path

from ManifestIO import (
    ManifestLoadError,
    ManifestSaveError,
    load_manifest,
    save_manifest,
)


class ManifestIOTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.manifest_path = self.root / "CharacterManifest.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_load_round_trip(self):
        original = {
            "metadata": {"manifestSchemaVersion": "1.0.0"},
            "identity": {"assetId": "CHR_Warrior_001", "displayName": "勇士"},
            "production": {"status": "InProgress"},
        }
        save_manifest(self.manifest_path, original)
        self.assertEqual(load_manifest(self.manifest_path), original)
        self.assertIn("勇士", self.manifest_path.read_text(encoding="utf-8"))

    def test_missing_file(self):
        with self.assertRaisesRegex(ManifestLoadError, "does not exist"):
            load_manifest(self.manifest_path)

    def test_invalid_json(self):
        self.manifest_path.write_text('{"identity": ', encoding="utf-8")
        with self.assertRaisesRegex(ManifestLoadError, "Invalid JSON"):
            load_manifest(self.manifest_path)

    def test_non_object_root(self):
        self.manifest_path.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
        with self.assertRaisesRegex(ManifestLoadError, "root must be a JSON object"):
            load_manifest(self.manifest_path)

    def test_save_rejects_non_dictionary(self):
        with self.assertRaises(ManifestSaveError):
            save_manifest(self.manifest_path, ["not", "a", "dictionary"])

    def test_serialization_failure_preserves_existing_file(self):
        original_text = '{"identity": {"assetId": "CHR_Original"}}\n'
        self.manifest_path.write_text(original_text, encoding="utf-8")
        with self.assertRaises(ManifestSaveError):
            save_manifest(self.manifest_path, {"unsupported": object()})
        self.assertEqual(self.manifest_path.read_text(encoding="utf-8"), original_text)

    def test_save_does_not_create_missing_parent(self):
        missing_path = self.root / "missing" / "CharacterManifest.json"
        with self.assertRaises(ManifestSaveError):
            save_manifest(missing_path, {"identity": {}})
        self.assertFalse(missing_path.parent.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
