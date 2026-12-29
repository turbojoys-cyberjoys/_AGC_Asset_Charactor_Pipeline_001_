
import copy
import tempfile
import unittest
from pathlib import Path

from CharacterAssetInitializer import initialize_character_asset
from ManifestVersionManager import create_manifest_version
from ManifestLoader import ManifestValidationError


class TestManifestVersionManager(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary directory for each test.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.asset_root = Path(self.temp_dir.name) / "CHR_Test_001"

        # Create a valid initial character manifest.
        self.manifest = initialize_character_asset(
            asset_root=self.asset_root,
            asset_id="CHR_TEST_001",
            display_name="Test Character",
            asset_type="Character",
            character_type="Humanoid",
            art_style="Stylized",
            description="Version manager test.",
        )

    def tearDown(self):
        # Remove temporary test files and directories.
        self.temp_dir.cleanup()

    def test_create_initial_version(self):
        # Act: create the first version.
        version = create_manifest_version(
            self.manifest,
            "Initial",
            "Initial character asset version.",
        )

        # Assert: the first version has no parent.
        self.assertIsNone(version["parentVersionId"])

        self.assertEqual(
            self.manifest["assetVersioning"]["currentVersionId"],
            version["versionId"],
        )

        self.assertEqual(
            len(self.manifest["assetVersioning"]["versions"]),
            1,
        )

    def test_create_version_generates_unique_id(self):
        # Act: create two versions.
        first = create_manifest_version(
            self.manifest,
            "Initial",
            "Initial version.",
        )

        second = create_manifest_version(
            self.manifest,
            "Geometry",
            "Geometry completed.",
        )

        # Assert: each version receives a different identifier.
        self.assertNotEqual(
            first["versionId"],
            second["versionId"],
        )

        self.assertTrue(first["versionId"].startswith("VER_"))
        self.assertTrue(second["versionId"].startswith("VER_"))

    def test_create_subsequent_version_references_parent(self):
        # Arrange: create the initial version.
        first = create_manifest_version(
            self.manifest,
            "Initial",
            "Initial version.",
        )

        # Act: create a subsequent version.
        second = create_manifest_version(
            self.manifest,
            "Geometry",
            "Geometry completed.",
        )

        # Assert: the new version references its parent.
        self.assertEqual(
            second["parentVersionId"],
            first["versionId"],
        )

    def test_create_version_updates_current_version(self):
        # Act: create a new version.
        version = create_manifest_version(
            self.manifest,
            "Initial",
            "Initial version.",
        )

        # Assert: the new version becomes current.
        self.assertEqual(
            self.manifest["assetVersioning"]["currentVersionId"],
            version["versionId"],
        )

    def test_create_version_captures_empty_snapshot(self):
        # Act: create a version for an asset with no asset records.
        version = create_manifest_version(
            self.manifest,
            "Initial",
            "Empty character asset.",
        )

        # Assert: all snapshot collections are present and empty.
        self.assertEqual(
            version["snapshot"],
            {
                "fileIds": [],
                "meshIds": [],
                "skeletonIds": [],
                "animationIds": [],
                "materialIds": [],
                "textureIds": [],
            },
        )


    def test_create_version_captures_existing_asset_ids(self):
        # Arrange: add a valid file record to the central file registry.
        self.manifest["files"].append({
            "fileId": "FILE_001",
            "role": "SourceMesh",
            "path": "02_Source/CHR_Test_001.fbx",
            "format": "FBX",
        })

        # Add representative logical geometry records.
        self.manifest["geometry"]["meshes"].append({
            "meshId": "MSH_001",
        })

        # Add a representative skeleton record.
        self.manifest["rig"]["skeletons"].append({
            "skeletonId": "SKL_001",
        })

        # Add representative animation, material and texture records.
        self.manifest["animations"].append({
            "animationId": "AN_001",
        })

        self.manifest["materials"].append({
            "materialId": "MAT_001",
        })

        self.manifest["textures"].append({
            "textureId": "TEX_001",
        })

        # Act: create a version containing the current asset IDs.
        version = create_manifest_version(
            self.manifest,
            "Initial",
            "Asset records added.",
        )

        # Assert: every logical ID is captured in the snapshot.
        self.assertEqual(
            version["snapshot"]["fileIds"],
            ["FILE_001"],
        )

        self.assertEqual(
            version["snapshot"]["meshIds"],
            ["MSH_001"],
        )

        self.assertEqual(
            version["snapshot"]["skeletonIds"],
            ["SKL_001"],
        )

        self.assertEqual(
            version["snapshot"]["animationIds"],
            ["AN_001"],
        )

        self.assertEqual(
            version["snapshot"]["materialIds"],
            ["MAT_001"],
        )

        self.assertEqual(
            version["snapshot"]["textureIds"],
            ["TEX_001"],
        )


    def test_create_version_updates_manifest_timestamp(self):
        # Arrange: record the original timestamp.
        original_timestamp = self.manifest["metadata"]["updatedAt"]

        # Act: create a version.
        create_manifest_version(
            self.manifest,
            "Initial",
            "Initial version.",
        )

        # Assert: the manifest timestamp is updated.
        self.assertNotEqual(
            self.manifest["metadata"]["updatedAt"],
            original_timestamp,
        )

    def test_create_version_records_change_information(self):
        # Act: create a version.
        version = create_manifest_version(
            self.manifest,
            "Rigging",
            "Character rigging completed.",
        )

        # Assert: the supplied change information is preserved.
        self.assertEqual(version["changeType"], "Rigging")
        self.assertEqual(
            version["description"],
            "Character rigging completed.",
        )

        self.assertTrue(version["createdAt"].endswith("Z"))

    def test_create_version_rejects_empty_change_type(self):
        # Act and assert: an empty change type is rejected.
        with self.assertRaises(ValueError):
            create_manifest_version(
                self.manifest,
                "",
                "Initial version.",
            )

    def test_create_version_rejects_empty_description(self):
        # Act and assert: an empty description is rejected.
        with self.assertRaises(ValueError):
            create_manifest_version(
                self.manifest,
                "Initial",
                "",
            )

    def test_create_version_rejects_invalid_argument_types(self):
        # Act and assert: unsupported argument types are rejected.
        with self.assertRaises(TypeError):
            create_manifest_version(
                self.manifest,
                123,
                "Initial version.",
            )

        with self.assertRaises(TypeError):
            create_manifest_version(
                self.manifest,
                "Initial",
                None,
            )

    def test_create_version_rejects_invalid_manifest(self):
        # Arrange: preserve the original manifest for comparison.
        original_manifest = copy.deepcopy(self.manifest)

        # Make the manifest structurally invalid.
        self.manifest["identity"]["displayName"] = ""

        # Act and assert: invalid manifests cannot receive versions.
        with self.assertRaises(ManifestValidationError):
            create_manifest_version(
                self.manifest,
                "Initial",
                "Initial version.",
            )

        # Assert: version history was not modified.
        self.assertEqual(
            self.manifest["assetVersioning"],
            original_manifest["assetVersioning"],
        )


if __name__ == "__main__":
    unittest.main()
