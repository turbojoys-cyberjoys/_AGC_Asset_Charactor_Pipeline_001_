
import copy
import unittest

from ManifestFileReferenceQuery import find_manifest_file_references


class TestManifestFileReferenceQuery(unittest.TestCase):

    def setUp(self):
        # Prepare a manifest with references across asset and history sections.
        self.manifest = {
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "FILE_001",
                    },
                ],
            },
            "rig": {
                "skeletons": [
                    {
                        "skeletonId": "SKL_001",
                        "sourceFileId": "FILE_002",
                    },
                ],
            },
            "animations": [
                {
                    "animationId": "AN_001",
                    "sourceFileId": "FILE_003",
                },
            ],
            "production": {
                "generationHistory": [
                    {
                        "generationId": "GEN_001",
                        "referenceFileIds": ["FILE_004"],
                        "outputFileIds": ["FILE_005"],
                    },
                ],
                "processingHistory": [
                    {
                        "processingId": "PROC_001",
                        "inputFileIds": ["FILE_006"],
                        "outputFileIds": ["FILE_007"],
                    },
                ],
                "validationHistory": [
                    {
                        "validationId": "VAL_001",
                        "targetFileIds": ["FILE_008"],
                    },
                ],
            },
        }

    def test_find_geometry_mesh_reference(self):
        # Find a file referenced by a geometry mesh.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_001",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["section"], "geometry.meshes")
        self.assertEqual(result[0]["recordId"], "MSH_001")
        self.assertEqual(result[0]["field"], "sourceFileId")

    def test_find_skeleton_reference(self):
        # Find a file referenced by a rig skeleton.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_002",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["section"], "rig.skeletons")
        self.assertEqual(result[0]["recordId"], "SKL_001")

    def test_find_animation_reference(self):
        # Find a file referenced by an animation.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_003",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["section"], "animations")
        self.assertEqual(result[0]["recordId"], "AN_001")

    def test_find_generation_reference_file(self):
        # Find a generation operation's reference input file.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_004",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["section"],
            "production.generationHistory",
        )
        self.assertEqual(result[0]["recordId"], "GEN_001")
        self.assertEqual(result[0]["field"], "referenceFileIds")

    def test_find_generation_output_file(self):
        # Find a file produced by a generation operation.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_005",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["field"],
            "outputFileIds",
        )

    def test_find_processing_input_file(self):
        # Find a processing operation's input file.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_006",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["section"],
            "production.processingHistory",
        )
        self.assertEqual(result[0]["recordId"], "PROC_001")
        self.assertEqual(result[0]["field"], "inputFileIds")

    def test_find_processing_output_file(self):
        # Find a processing operation's output file.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_007",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["field"], "outputFileIds")

    def test_find_validation_target_file(self):
        # Find a file targeted by a validation run.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_008",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["section"],
            "production.validationHistory",
        )
        self.assertEqual(result[0]["recordId"], "VAL_001")
        self.assertEqual(result[0]["field"], "targetFileIds")

    def test_find_multiple_references_to_same_file(self):
        # A file can be referenced by more than one manifest record.
        self.manifest["animations"].append({
            "animationId": "AN_002",
            "sourceFileId": "FILE_001",
        })

        result = find_manifest_file_references(
            self.manifest,
            "FILE_001",
        )

        self.assertEqual(len(result), 2)

    def test_find_unreferenced_file_returns_empty_list(self):
        # Return an empty list when no supported section references the ID.
        result = find_manifest_file_references(
            self.manifest,
            "FILE_UNUSED",
        )

        self.assertEqual(result, [])

    def test_missing_optional_sections_return_empty_list(self):
        # Allow a minimal manifest without optional reference sections.
        result = find_manifest_file_references(
            {},
            "FILE_001",
        )

        self.assertEqual(result, [])

    def test_query_does_not_modify_manifest(self):
        # Verify that the reference query is read-only.
        original = copy.deepcopy(self.manifest)

        find_manifest_file_references(
            self.manifest,
            "FILE_001",
        )

        self.assertEqual(self.manifest, original)

    def test_invalid_manifest_root_raises_type_error(self):
        # Reject unsupported manifest root types.
        with self.assertRaises(TypeError):
            find_manifest_file_references(
                [],
                "FILE_001",
            )

    def test_empty_file_id_raises_value_error(self):
        # Require a non-empty file identifier.
        with self.assertRaises(ValueError):
            find_manifest_file_references(
                self.manifest,
                "",
            )

    def test_invalid_geometry_type_raises_value_error(self):
        # Reject malformed geometry sections.
        broken_manifest = {"geometry": []}

        with self.assertRaises(ValueError):
            find_manifest_file_references(
                broken_manifest,
                "FILE_001",
            )

    def test_invalid_history_collection_raises_value_error(self):
        # Reject malformed history collections.
        broken_manifest = {
            "production": {
                "generationHistory": {},
            },
        }

        with self.assertRaises(ValueError):
            find_manifest_file_references(
                broken_manifest,
                "FILE_001",
            )

    def test_invalid_history_reference_list_raises_value_error(self):
        # Reject malformed file-reference collections.
        broken_manifest = {
            "production": {
                "generationHistory": [
                    {
                        "generationId": "GEN_001",
                        "referenceFileIds": "FILE_001",
                    },
                ],
            },
        }

        with self.assertRaises(ValueError):
            find_manifest_file_references(
                broken_manifest,
                "FILE_001",
            )


if __name__ == "__main__":
    unittest.main()
