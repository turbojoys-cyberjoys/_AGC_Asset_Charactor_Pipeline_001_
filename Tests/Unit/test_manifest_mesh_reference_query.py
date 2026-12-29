
import copy
import unittest

from ManifestMeshReferenceQuery import find_manifest_mesh_references


class TestManifestMeshReferenceQuery(unittest.TestCase):

    def setUp(self):
        # Create a manifest with both supported mesh reference locations.
        self.manifest = {
            "rig": {
                "meshBindings": [
                    {
                        "skeletonId": "SKL_001",
                        "meshId": "MSH_001"
                    },
                    {
                        "skeletonId": "SKL_002",
                        "meshId": "MSH_002"
                    }
                ]
            },
            "assetVersioning": {
                "currentVersionId": "VER_002",
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "meshIds": ["MSH_001", "MSH_002"]
                        }
                    },
                    {
                        "versionId": "VER_002",
                        "snapshot": {
                            "meshIds": ["MSH_002"]
                        }
                    }
                ]
            }
        }

    def test_finds_mesh_binding_reference(self):
        # Verify that the mesh binding reference is found.
        references = find_manifest_mesh_references(
            self.manifest,
            "MSH_001"
        )

        binding_references = [
            item for item in references
            if item["section"] == "rig.meshBindings"
        ]

        self.assertEqual(len(binding_references), 1)
        self.assertEqual(binding_references[0]["recordId"], "SKL_001")
        self.assertEqual(binding_references[0]["field"], "meshId")

    def test_finds_version_snapshot_reference(self):
        # Verify that the version snapshot reference is found.
        references = find_manifest_mesh_references(
            self.manifest,
            "MSH_001"
        )

        snapshot_references = [
            item for item in references
            if item["section"] == "assetVersioning.versions.snapshot"
        ]

        self.assertEqual(len(snapshot_references), 1)
        self.assertEqual(snapshot_references[0]["recordId"], "VER_001")
        self.assertEqual(
            snapshot_references[0]["field"],
            "snapshot.meshIds"
        )

    def test_finds_all_reference_locations(self):
        # Verify that binding and version references are all returned.
        references = find_manifest_mesh_references(
            self.manifest,
            "MSH_002"
        )

        self.assertEqual(len(references), 3)

    def test_returns_empty_list_when_unreferenced(self):
        # Verify that an unreferenced mesh produces an empty result.
        references = find_manifest_mesh_references(
            self.manifest,
            "MSH_999"
        )

        self.assertEqual(references, [])

    def test_preserves_manifest_data(self):
        # Verify that querying references does not modify the manifest.
        original = copy.deepcopy(self.manifest)

        find_manifest_mesh_references(self.manifest, "MSH_001")

        self.assertEqual(self.manifest, original)

    def test_preserves_multiple_binding_references(self):
        # Verify that separate bindings are not deduplicated.
        self.manifest["rig"]["meshBindings"].append({
            "skeletonId": "SKL_003",
            "meshId": "MSH_001"
        })

        references = find_manifest_mesh_references(
            self.manifest,
            "MSH_001"
        )

        binding_references = [
            item for item in references
            if item["section"] == "rig.meshBindings"
        ]

        self.assertEqual(len(binding_references), 2)

    def test_handles_missing_optional_sections(self):
        # Verify that absent reference sections produce no errors.
        references = find_manifest_mesh_references(
            {},
            "MSH_001"
        )

        self.assertEqual(references, [])

    def test_handles_missing_mesh_bindings(self):
        # Verify that a rig without meshBindings is accepted.
        manifest = {"rig": {}}

        references = find_manifest_mesh_references(
            manifest,
            "MSH_001"
        )

        self.assertEqual(references, [])

    def test_handles_missing_version_snapshots(self):
        # Verify that versions without snapshots are skipped.
        manifest = {
            "assetVersioning": {
                "versions": [
                    {"versionId": "VER_001"}
                ]
            }
        }

        references = find_manifest_mesh_references(
            manifest,
            "MSH_001"
        )

        self.assertEqual(references, [])

    def test_rejects_non_dictionary_manifest(self):
        # Verify that the manifest root must be a dictionary.
        with self.assertRaises(ValueError):
            find_manifest_mesh_references([], "MSH_001")

    def test_rejects_empty_mesh_id(self):
        # Verify that an empty mesh ID is rejected.
        with self.assertRaises(ValueError):
            find_manifest_mesh_references(self.manifest, "")

    def test_rejects_non_string_mesh_id(self):
        # Verify that a non-string mesh ID is rejected.
        with self.assertRaises(ValueError):
            find_manifest_mesh_references(self.manifest, 123)

    def test_rejects_invalid_rig_section(self):
        # Verify that a malformed rig section is rejected.
        manifest = {"rig": []}

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_mesh_bindings(self):
        # Verify that meshBindings must be a list.
        manifest = {"rig": {"meshBindings": {}}}

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_mesh_binding_record(self):
        # Verify that every mesh binding must be a dictionary.
        manifest = {"rig": {"meshBindings": ["invalid"]}}

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_asset_versioning_section(self):
        # Verify that assetVersioning must be a dictionary.
        manifest = {"assetVersioning": []}

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_versions_list(self):
        # Verify that versions must be a list.
        manifest = {"assetVersioning": {"versions": {}}}

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_version_record(self):
        # Verify that each version record must be a dictionary.
        manifest = {
            "assetVersioning": {
                "versions": ["invalid"]
            }
        }

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_snapshot(self):
        # Verify that a present snapshot must be a dictionary.
        manifest = {
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": []
                    }
                ]
            }
        }

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")

    def test_rejects_invalid_snapshot_mesh_ids(self):
        # Verify that snapshot meshIds must be a list.
        manifest = {
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "meshIds": "MSH_001"
                        }
                    }
                ]
            }
        }

        with self.assertRaises(ValueError):
            find_manifest_mesh_references(manifest, "MSH_001")


if __name__ == "__main__":
    unittest.main()
