
import copy
import unittest
from datetime import datetime

from ManifestUpdater import update_manifest_timestamp


class TestManifestUpdater(unittest.TestCase):

    def setUp(self):
        # Create a representative manifest for updater tests.
        self.manifest = {
            "metadata": {
                "manifestSchemaVersion": "1.0",
                "createdAt": "2026-12-25T09:00:00Z",
                "updatedAt": "2026-12-25T09:00:00Z",
                "pipelineVersion": "0.1.0",
            },
            "identity": {
                "assetId": "CHR_Warrior_001",
                "displayName": "Warrior",
            },
            "files": [],
            "production": {
                "status": "NotStarted",
            },
        }

    def test_update_timestamp_returns_manifest(self):
        # Verify that the original manifest is returned.
        result = update_manifest_timestamp(self.manifest)

        self.assertIs(result, self.manifest)

    def test_update_timestamp_changes_updated_at(self):
        # Verify that the modification timestamp is refreshed.
        original_timestamp = self.manifest["metadata"]["updatedAt"]

        result = update_manifest_timestamp(self.manifest)

        self.assertNotEqual(
            result["metadata"]["updatedAt"],
            original_timestamp,
        )

    def test_update_timestamp_preserves_created_at(self):
        # Verify that the original creation timestamp remains unchanged.
        original_timestamp = self.manifest["metadata"]["createdAt"]

        update_manifest_timestamp(self.manifest)

        self.assertEqual(
            self.manifest["metadata"]["createdAt"],
            original_timestamp,
        )

    def test_update_timestamp_uses_utc_iso_format(self):
        # Verify that the updated timestamp is a UTC ISO 8601 string.
        update_manifest_timestamp(self.manifest)

        timestamp = self.manifest["metadata"]["updatedAt"]

        self.assertTrue(timestamp.endswith("Z"))

        parsed_timestamp = datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )

        self.assertIsNotNone(parsed_timestamp.tzinfo)
        self.assertEqual(parsed_timestamp.utcoffset().total_seconds(), 0)

    def test_update_timestamp_preserves_other_metadata(self):
        # Verify that unrelated metadata fields are not modified.
        original_metadata = copy.deepcopy(self.manifest["metadata"])

        update_manifest_timestamp(self.manifest)

        for key, value in original_metadata.items():
            if key != "updatedAt":
                self.assertEqual(
                    self.manifest["metadata"][key],
                    value,
                )

    def test_update_timestamp_preserves_other_manifest_sections(self):
        # Verify that sections outside metadata remain unchanged.
        original_identity = copy.deepcopy(self.manifest["identity"])
        original_files = copy.deepcopy(self.manifest["files"])
        original_production = copy.deepcopy(self.manifest["production"])

        update_manifest_timestamp(self.manifest)

        self.assertEqual(self.manifest["identity"], original_identity)
        self.assertEqual(self.manifest["files"], original_files)
        self.assertEqual(
            self.manifest["production"],
            original_production,
        )

    def test_update_timestamp_rejects_non_dictionary_root(self):
        # Verify that invalid manifest root types are rejected.
        invalid_values = [None, [], "invalid", 123]

        for value in invalid_values:
            with self.subTest(manifest=value):
                with self.assertRaises(TypeError):
                    update_manifest_timestamp(value)

    def test_update_timestamp_rejects_missing_metadata(self):
        # Verify that a missing metadata section is rejected.
        with self.assertRaises(ValueError):
            update_manifest_timestamp({})

    def test_update_timestamp_rejects_non_dictionary_metadata(self):
        # Verify that malformed metadata sections are rejected.
        invalid_values = [None, [], "invalid", 123]

        for value in invalid_values:
            with self.subTest(metadata=value):
                manifest = {"metadata": value}

                with self.assertRaises(ValueError):
                    update_manifest_timestamp(manifest)


if __name__ == "__main__":
    unittest.main()
