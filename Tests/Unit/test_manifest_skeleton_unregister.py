
import copy
import unittest

from ManifestSkeletonUnregister import unregister_manifest_skeleton


class TestManifestSkeletonUnregister(unittest.TestCase):

    def setUp(self):
        # Create a manifest with two skeletons and no references.
        self.manifest = {
            "rig": {
                "skeletons": [
                    {
                        "skeletonId": "SKL_HUMANOID",
                        "skeletonName": "Humanoid",
                        "skeletonType": "Humanoid",
                        "sourceFileId": "FILE_SKELETON_001"
                    },
                    {
                        "skeletonId": "SKL_CUSTOM",
                        "skeletonName": "Custom",
                        "skeletonType": "Custom",
                        "sourceFileId": "FILE_SKELETON_002"
                    }
                ],
                "meshBindings": []
            },
            "animations": [],
            "assetVersioning": {
                "versions": []
            },
            "files": [
                {
                    "fileId": "FILE_SKELETON_001",
                    "role": "SkeletonSource",
                    "path": "04_Rigging/Humanoid.fbx",
                    "format": "FBX"
                },
                {
                    "fileId": "FILE_SKELETON_002",
                    "role": "SkeletonSource",
                    "path": "04_Rigging/Custom.fbx",
                    "format": "FBX"
                }
            ]
        }

    def test_unregister_existing_unreferenced_skeleton(self):
        # Remove the humanoid skeleton from the manifest.
        updated_manifest = unregister_manifest_skeleton(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that only the requested skeleton record was removed.
        skeleton_ids = [
            skeleton["skeletonId"]
            for skeleton in updated_manifest["rig"]["skeletons"]
        ]

        self.assertEqual(skeleton_ids, ["SKL_CUSTOM"])

    def test_unregister_preserves_other_skeleton_records(self):
        # Preserve the other skeleton record for comparison.
        original_custom = copy.deepcopy(
            self.manifest["rig"]["skeletons"][1]
        )

        # Remove the humanoid skeleton.
        updated_manifest = unregister_manifest_skeleton(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that the unrelated skeleton remains unchanged.
        self.assertEqual(
            updated_manifest["rig"]["skeletons"][0],
            original_custom
        )

    def test_unregister_returns_independent_manifest_copy(self):
        # Remove a skeleton and obtain the updated manifest.
        updated_manifest = unregister_manifest_skeleton(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that the returned manifest is a separate object.
        self.assertIsNot(updated_manifest, self.manifest)
        self.assertIsNot(
            updated_manifest["rig"],
            self.manifest["rig"]
        )
        self.assertIsNot(
            updated_manifest["rig"]["skeletons"],
            self.manifest["rig"]["skeletons"]
        )

    def test_unregister_does_not_modify_original_manifest(self):
        # Preserve the original manifest for comparison.
        original = copy.deepcopy(self.manifest)

        # Run the unregister operation.
        unregister_manifest_skeleton(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that the caller's manifest remains unchanged.
        self.assertEqual(self.manifest, original)

    def test_unregister_preserves_file_registry(self):
        # Preserve the original file registry.
        original_files = copy.deepcopy(self.manifest["files"])

        # Remove the skeleton registry record.
        updated_manifest = unregister_manifest_skeleton(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that physical file records are not removed.
        self.assertEqual(updated_manifest["files"], original_files)

    def test_unregister_rejects_referenced_mesh_binding(self):
        # Add a mesh binding that references the target skeleton.
        self.manifest["rig"]["meshBindings"].append({
            "meshId": "MSH_BODY",
            "skeletonId": "SKL_HUMANOID"
        })

        # Prevent removal while a mesh binding references the skeleton.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                "SKL_HUMANOID"
            )

    def test_unregister_rejects_referenced_animation(self):
        # Add an animation that references the target skeleton.
        self.manifest["animations"].append({
            "animationId": "AN_IDLE",
            "skeletonId": "SKL_HUMANOID"
        })

        # Prevent removal while an animation references the skeleton.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                "SKL_HUMANOID"
            )

    def test_unregister_rejects_historical_version_reference(self):
        # Add a historical snapshot that references the target skeleton.
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "skeletonIds": ["SKL_HUMANOID"]
            }
        })

        # Prevent removal while version history references the skeleton.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                "SKL_HUMANOID"
            )

    def test_unregister_rejects_multiple_reference_types(self):
        # Add references from a mesh binding, animation, and version.
        self.manifest["rig"]["meshBindings"].append({
            "meshId": "MSH_BODY",
            "skeletonId": "SKL_HUMANOID"
        })
        self.manifest["animations"].append({
            "animationId": "AN_IDLE",
            "skeletonId": "SKL_HUMANOID"
        })
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "skeletonIds": ["SKL_HUMANOID"]
            }
        })

        # Verify that all reference types prevent removal.
        with self.assertRaises(ValueError) as context:
            unregister_manifest_skeleton(
                self.manifest,
                "SKL_HUMANOID"
            )

        self.assertIn("still referenced", str(context.exception))

    def test_unregister_rejects_missing_skeleton(self):
        # Reject an ID that is not registered.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                "SKL_MISSING"
            )

    def test_unregister_rejects_duplicate_skeleton_id(self):
        # Add a duplicate skeleton ID to create an ambiguous registry.
        self.manifest["rig"]["skeletons"].append(
            copy.deepcopy(self.manifest["rig"]["skeletons"][0])
        )

        # Reject removal rather than arbitrarily deleting one record.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                "SKL_HUMANOID"
            )

    def test_unregister_rejects_invalid_manifest_root(self):
        # Reject a manifest root that is not a dictionary.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                [],
                "SKL_HUMANOID"
            )

    def test_unregister_rejects_empty_skeleton_id(self):
        # Reject an empty skeleton ID.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                ""
            )

    def test_unregister_rejects_non_string_skeleton_id(self):
        # Reject a skeleton ID with the wrong type.
        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                self.manifest,
                123
            )

    def test_unregister_rejects_invalid_skeleton_registry(self):
        # Reject a malformed skeleton registry.
        manifest = {
            "rig": {
                "skeletons": {}
            }
        }

        with self.assertRaises(ValueError):
            unregister_manifest_skeleton(
                manifest,
                "SKL_HUMANOID"
            )


if __name__ == "__main__":
    unittest.main()
