
import copy
import tempfile
import unittest
from pathlib import Path

from CharacterAssetInitializer import initialize_character_asset
from ManifestVersionManager import create_manifest_version
from ManifestVersionQuery import (
    get_current_version,
    get_version_by_id,
    list_manifest_versions,
    get_parent_version,
    get_version_history_chain,
)


class TestManifestVersionQuery(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary directory for each test.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.asset_root = Path(self.temp_dir.name) / "CHR_QUERY_001"

        # Create a valid initial character manifest.
        self.manifest = initialize_character_asset(
            asset_root=self.asset_root,
            asset_id="CHR_QUERY_001",
            display_name="Query Test Character",
            asset_type="Character",
            character_type="Humanoid",
            art_style="Stylized",
        )

        # Create an initial version.
        self.version_a = create_manifest_version(
            self.manifest,
            "Initial",
            "Initial character version.",
        )

        # Create a second version.
        self.version_b = create_manifest_version(
            self.manifest,
            "Geometry",
            "Geometry completed.",
        )

        # Create a third version.
        self.version_c = create_manifest_version(
            self.manifest,
            "Rigging",
            "Rigging completed.",
        )

    def tearDown(self):
        # Remove temporary test files and directories.
        self.temp_dir.cleanup()

    def test_get_current_version(self):
        # Act: retrieve the current version.
        version = get_current_version(self.manifest)

        # Assert: the newest version is returned.
        self.assertEqual(
            version["versionId"],
            self.version_c["versionId"],
        )

    def test_get_current_version_returns_none_when_uninitialized(self):
        # Arrange: create an unversioned manifest.
        manifest = copy.deepcopy(self.manifest)
        manifest["assetVersioning"] = {
            "currentVersionId": None,
            "versions": [],
        }

        # Act: retrieve the current version.
        version = get_current_version(manifest)

        # Assert: no version is returned.
        self.assertIsNone(version)

    def test_get_version_by_id(self):
        # Act: retrieve an existing version.
        version = get_version_by_id(
            self.manifest,
            self.version_b["versionId"],
        )

        # Assert: the requested version is returned.
        self.assertEqual(
            version["versionId"],
            self.version_b["versionId"],
        )

    def test_get_version_by_id_returns_none_when_missing(self):
        # Act: retrieve an unknown version identifier.
        version = get_version_by_id(
            self.manifest,
            "VER_DOES_NOT_EXIST",
        )

        # Assert: no version is returned.
        self.assertIsNone(version)

    def test_list_manifest_versions(self):
        # Act: retrieve the version history.
        versions = list_manifest_versions(self.manifest)

        # Assert: all versions are returned in chronological order.
        self.assertEqual(len(versions), 3)

        self.assertEqual(
            [item["versionId"] for item in versions],
            [
                self.version_a["versionId"],
                self.version_b["versionId"],
                self.version_c["versionId"],
            ],
        )

    def test_list_manifest_versions_does_not_modify_manifest(self):
        # Arrange: copy the original version history.
        original_versions = copy.deepcopy(
            self.manifest["assetVersioning"]["versions"]
        )

        # Act: retrieve the sorted version history.
        list_manifest_versions(self.manifest)

        # Assert: the original history remains unchanged.
        self.assertEqual(
            self.manifest["assetVersioning"]["versions"],
            original_versions,
        )

    def test_get_parent_version(self):
        # Act: retrieve the parent of the third version.
        parent = get_parent_version(
            self.manifest,
            self.version_c["versionId"],
        )

        # Assert: the second version is returned.
        self.assertEqual(
            parent["versionId"],
            self.version_b["versionId"],
        )

    def test_get_initial_version_parent_returns_none(self):
        # Act: retrieve the parent of the initial version.
        parent = get_parent_version(
            self.manifest,
            self.version_a["versionId"],
        )

        # Assert: the initial version has no parent.
        self.assertIsNone(parent)

    def test_get_version_history_chain(self):
        # Act: retrieve the complete ancestor chain.
        history = get_version_history_chain(
            self.manifest,
            self.version_c["versionId"],
        )

        # Assert: versions are returned newest to oldest.
        self.assertEqual(
            [item["versionId"] for item in history],
            [
                self.version_c["versionId"],
                self.version_b["versionId"],
                self.version_a["versionId"],
            ],
        )

    def test_get_version_history_chain_returns_empty_when_missing(self):
        # Act: request a nonexistent version chain.
        history = get_version_history_chain(
            self.manifest,
            "VER_DOES_NOT_EXIST",
        )

        # Assert: no history is returned.
        self.assertEqual(history, [])

    def test_get_version_by_id_rejects_invalid_identifier(self):
        # Act and assert: invalid identifiers are rejected.
        with self.assertRaises(ValueError):
            get_version_by_id(self.manifest, "")

        with self.assertRaises(TypeError):
            get_version_by_id(self.manifest, None)

    def test_query_functions_reject_invalid_manifest_root(self):
        # Act and assert: invalid manifest roots are rejected.
        with self.assertRaises(TypeError):
            get_current_version([])

        with self.assertRaises(TypeError):
            list_manifest_versions(None)

    def test_history_chain_detects_cycle(self):
        # Arrange: create a cycle in the parent references.
        self.version_a["parentVersionId"] = self.version_c["versionId"]

        # Act and assert: the cycle is detected.
        with self.assertRaises(ValueError):
            get_version_history_chain(
                self.manifest,
                self.version_c["versionId"],
            )


if __name__ == "__main__":
    unittest.main()
