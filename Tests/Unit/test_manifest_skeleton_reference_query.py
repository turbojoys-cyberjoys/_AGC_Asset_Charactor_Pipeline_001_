
import copy
import unittest

from ManifestSkeletonReferenceQuery import (
    find_manifest_skeleton_references,
)


class TestManifestSkeletonReferenceQuery(unittest.TestCase):

    def setUp(self):
        # Create a manifest containing references in all supported locations.
        self.manifest = {
            "rig": {
                "meshBindings": [
                    {
                        "meshId": "MSH_BODY",
                        "skeletonId": "SKL_HUMANOID"
                    },
                    {
                        "meshId": "MSH_ARMOR",
                        "skeletonId": "SKL_HUMANOID"
                    },
                    {
                        "meshId": "MSH_PROP",
                        "skeletonId": "SKL_CUSTOM"
                    }
                ]
            },
            "animations": [
                {
                    "animationId": "AN_IDLE",
                    "skeletonId": "SKL_HUMANOID"
                },
                {
                    "animationId": "AN_WALK",
                    "skeletonId": "SKL_HUMANOID"
                },
                {
                    "animationId": "AN_CUSTOM",
                    "skeletonId": "SKL_CUSTOM"
                }
            ],
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "skeletonIds": ["SKL_HUMANOID"]
                        }
                    },
                    {
                        "versionId": "VER_002",
                        "snapshot": {
                            "skeletonIds": ["SKL_HUMANOID", "SKL_CUSTOM"]
                        }
                    }
                ]
            }
        }

    def test_find_references_across_all_supported_sections(self):
        # Find references to the humanoid skeleton.
        references = find_manifest_skeleton_references(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that all five matching references are returned.
        self.assertEqual(len(references), 6)

        self.assertEqual(
            [reference["section"] for reference in references],
            [
                "rig.meshBindings",
                "rig.meshBindings",
                "animations",
                "animations",
                "assetVersioning.versions.snapshot",
                "assetVersioning.versions.snapshot",
            ]
        )

    def test_mesh_binding_reference_contains_mesh_id(self):
        # Find references to the humanoid skeleton.
        references = find_manifest_skeleton_references(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that a mesh binding identifies its mesh record.
        self.assertEqual(references[0], {
            "section": "rig.meshBindings",
            "recordId": "MSH_BODY",
            "field": "skeletonId",
        })

    def test_animation_reference_contains_animation_id(self):
        # Find references to the humanoid skeleton.
        references = find_manifest_skeleton_references(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that an animation reference identifies its animation record.
        self.assertEqual(references[2], {
            "section": "animations",
            "recordId": "AN_IDLE",
            "field": "skeletonId",
        })

    def test_version_reference_contains_version_id(self):
        # Find references to the humanoid skeleton.
        references = find_manifest_skeleton_references(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that a snapshot reference identifies its version record.
        self.assertEqual(references[4], {
            "section": "assetVersioning.versions.snapshot",
            "recordId": "VER_001",
            "field": "skeletonIds",
        })

    def test_find_references_for_another_skeleton(self):
        # Find references to the custom skeleton.
        references = find_manifest_skeleton_references(
            self.manifest,
            "SKL_CUSTOM"
        )

        # Verify that current and historical references are returned.
        self.assertEqual(len(references), 3)
        self.assertEqual(references[0]["recordId"], "MSH_PROP")
        self.assertEqual(references[1]["recordId"], "AN_CUSTOM")
        self.assertEqual(references[2]["recordId"], "VER_002")


    def test_unreferenced_skeleton_returns_empty_list(self):
        # Search for a skeleton that has no references.
        references = find_manifest_skeleton_references(
            self.manifest,
            "SKL_UNUSED"
        )

        # Verify that no references are reported.
        self.assertEqual(references, [])

    def test_empty_manifest_sections_return_empty_list(self):
        # Search a manifest with empty reference collections.
        manifest = {
            "rig": {"meshBindings": []},
            "animations": [],
            "assetVersioning": {"versions": []},
        }

        references = find_manifest_skeleton_references(
            manifest,
            "SKL_UNUSED"
        )

        # Verify that empty collections are handled correctly.
        self.assertEqual(references, [])

    def test_missing_optional_sections_return_empty_list(self):
        # Search a manifest where optional reference sections are absent.
        references = find_manifest_skeleton_references(
            {},
            "SKL_UNUSED"
        )

        # Verify that absent sections are treated as empty.
        self.assertEqual(references, [])

    def test_does_not_modify_manifest(self):
        # Preserve the original manifest for comparison.
        original = copy.deepcopy(self.manifest)

        # Run the reference query.
        find_manifest_skeleton_references(
            self.manifest,
            "SKL_HUMANOID"
        )

        # Verify that the query did not modify the manifest.
        self.assertEqual(self.manifest, original)

    def test_invalid_manifest_root_raises_value_error(self):
        # Reject a manifest root that is not a dictionary.
        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                [],
                "SKL_HUMANOID"
            )

    def test_empty_skeleton_id_raises_value_error(self):
        # Reject an empty skeleton ID.
        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                self.manifest,
                ""
            )

    def test_non_string_skeleton_id_raises_value_error(self):
        # Reject a skeleton ID with the wrong type.
        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                self.manifest,
                123
            )

    def test_invalid_rig_type_raises_value_error(self):
        # Reject a malformed rig section.
        manifest = {"rig": []}

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_invalid_mesh_bindings_type_raises_value_error(self):
        # Reject a malformed mesh binding collection.
        manifest = {
            "rig": {"meshBindings": {}}
        }

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_non_dictionary_mesh_binding_raises_value_error(self):
        # Reject a malformed mesh binding record.
        manifest = {
            "rig": {"meshBindings": ["invalid"]}
        }

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_invalid_mesh_binding_skeleton_id_raises_value_error(self):
        # Reject an invalid skeleton reference in a mesh binding.
        manifest = {
            "rig": {
                "meshBindings": [
                    {
                        "meshId": "MSH_BODY",
                        "skeletonId": ""
                    }
                ]
            }
        }

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_non_dictionary_animation_raises_value_error(self):
        # Reject a malformed animation record.
        manifest = {"animations": ["invalid"]}

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_invalid_animation_skeleton_id_raises_value_error(self):
        # Reject an invalid skeleton reference in an animation.
        manifest = {
            "animations": [
                {
                    "animationId": "AN_IDLE",
                    "skeletonId": 123
                }
            ]
        }

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_invalid_asset_versioning_type_raises_value_error(self):
        # Reject a malformed asset versioning section.
        manifest = {"assetVersioning": []}

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_non_dictionary_version_record_raises_value_error(self):
        # Reject a malformed version record.
        manifest = {
            "assetVersioning": {
                "versions": ["invalid"]
            }
        }

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )

    def test_invalid_snapshot_skeleton_ids_type_raises_value_error(self):
        # Reject a malformed snapshot skeleton reference collection.
        manifest = {
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "skeletonIds": "SKL_HUMANOID"
                        }
                    }
                ]
            }
        }

        with self.assertRaises(ValueError):
            find_manifest_skeleton_references(
                manifest,
                "SKL_HUMANOID"
            )


if __name__ == "__main__":
    unittest.main()
