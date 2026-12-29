
import copy
import unittest

from ManifestMeshManager import (
    register_manifest_mesh,
    get_manifest_mesh,
    list_manifest_meshes,
)


class TestManifestMeshManager(unittest.TestCase):

    def setUp(self):
        # Prepare a manifest with an initialized geometry mesh registry.
        self.manifest = {
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "FILE_001",
                        "deformable": True,
                        "vertexCount": 12000,
                    },
                    {
                        "meshId": "MSH_002",
                        "sourceFileId": "FILE_002",
                        "deformable": False,
                        "vertexCount": 2500,
                    },
                ],
            },
        }

        # Prepare a valid mesh record for registration tests.
        self.new_mesh = {
            "meshId": "MSH_003",
            "sourceFileId": "FILE_003",
            "deformable": True,
            "vertexCount": 8000,
            "materialAssignments": [],
        }

    def test_register_manifest_mesh(self):
        # Register a new logical mesh and verify it enters the registry.
        result = register_manifest_mesh(
            self.manifest,
            self.new_mesh,
        )

        self.assertEqual(len(self.manifest["geometry"]["meshes"]), 3)
        self.assertEqual(result["meshId"], "MSH_003")
        self.assertEqual(result["sourceFileId"], "FILE_003")

    def test_register_returns_independent_record(self):
        # Ensure changing the returned record does not alter the registry.
        result = register_manifest_mesh(
            self.manifest,
            self.new_mesh,
        )

        result["deformable"] = False

        self.assertTrue(
            self.manifest["geometry"]["meshes"][-1]["deformable"]
        )

    def test_register_copies_input_record(self):
        # Ensure later changes to the input record do not affect the registry.
        input_record = copy.deepcopy(self.new_mesh)

        register_manifest_mesh(self.manifest, input_record)
        input_record["sourceFileId"] = "FILE_CHANGED"

        self.assertEqual(
            self.manifest["geometry"]["meshes"][-1]["sourceFileId"],
            "FILE_003",
        )

    def test_register_duplicate_mesh_id_raises_value_error(self):
        # Prevent two mesh records from sharing the same logical ID.
        duplicate = {
            "meshId": "MSH_001",
            "sourceFileId": "FILE_003",
            "deformable": True,
        }

        with self.assertRaises(ValueError):
            register_manifest_mesh(self.manifest, duplicate)

    def test_register_invalid_record_type_raises_type_error(self):
        # Reject records that are not dictionaries.
        with self.assertRaises(TypeError):
            register_manifest_mesh(self.manifest, [])

    def test_register_missing_mesh_id_raises_value_error(self):
        # Require every mesh to have a stable logical identifier.
        invalid_mesh = {
            "sourceFileId": "FILE_003",
            "deformable": True,
        }

        with self.assertRaises(ValueError):
            register_manifest_mesh(self.manifest, invalid_mesh)

    def test_register_missing_source_file_id_raises_value_error(self):
        # Require every mesh to identify its source file.
        invalid_mesh = {
            "meshId": "MSH_003",
            "deformable": True,
        }

        with self.assertRaises(ValueError):
            register_manifest_mesh(self.manifest, invalid_mesh)

    def test_register_invalid_deformable_type_raises_value_error(self):
        # Require deformable to be an actual boolean value.
        invalid_mesh = {
            "meshId": "MSH_003",
            "sourceFileId": "FILE_003",
            "deformable": "true",
        }

        with self.assertRaises(ValueError):
            register_manifest_mesh(self.manifest, invalid_mesh)

    def test_register_empty_required_field_raises_value_error(self):
        # Reject required fields containing empty strings.
        invalid_mesh = {
            "meshId": " ",
            "sourceFileId": "FILE_003",
            "deformable": True,
        }

        with self.assertRaises(ValueError):
            register_manifest_mesh(self.manifest, invalid_mesh)

    def test_get_manifest_mesh_returns_matching_record(self):
        # Retrieve a mesh by its registered logical ID.
        result = get_manifest_mesh(self.manifest, "MSH_002")

        self.assertEqual(result["sourceFileId"], "FILE_002")
        self.assertFalse(result["deformable"])

    def test_get_manifest_mesh_returns_none_when_missing(self):
        # Return None when no mesh matches the requested ID.
        result = get_manifest_mesh(self.manifest, "MSH_MISSING")

        self.assertIsNone(result)

    def test_get_manifest_mesh_returns_copy(self):
        # Ensure callers cannot modify the registry through a query result.
        result = get_manifest_mesh(self.manifest, "MSH_001")
        result["deformable"] = False

        self.assertTrue(
            self.manifest["geometry"]["meshes"][0]["deformable"]
        )

    def test_get_manifest_mesh_rejects_empty_id(self):
        # Require a non-empty mesh identifier.
        with self.assertRaises(ValueError):
            get_manifest_mesh(self.manifest, "")

    def test_list_manifest_meshes_returns_all_records(self):
        # Retrieve the complete logical mesh registry.
        result = list_manifest_meshes(self.manifest)

        self.assertEqual(len(result), 2)
        self.assertEqual(
            [mesh["meshId"] for mesh in result],
            ["MSH_001", "MSH_002"],
        )

    def test_list_manifest_meshes_filters_deformable(self):
        # Retrieve only meshes intended for deformation.
        result = list_manifest_meshes(
            self.manifest,
            deformable=True,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["meshId"], "MSH_001")

    def test_list_manifest_meshes_filters_non_deformable(self):
        # Retrieve only meshes not intended for deformation.
        result = list_manifest_meshes(
            self.manifest,
            deformable=False,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["meshId"], "MSH_002")

    def test_list_manifest_meshes_returns_empty_list_when_no_match(self):
        # Return an empty collection when no mesh matches the filter.
        self.manifest["geometry"]["meshes"] = []

        result = list_manifest_meshes(
            self.manifest,
            deformable=True,
        )

        self.assertEqual(result, [])

    def test_list_manifest_meshes_returns_independent_records(self):
        # Ensure modifications to query results do not affect the registry.
        result = list_manifest_meshes(self.manifest)
        result[0]["meshId"] = "MSH_CHANGED"

        self.assertEqual(
            self.manifest["geometry"]["meshes"][0]["meshId"],
            "MSH_001",
        )

    def test_invalid_manifest_root_raises_type_error(self):
        # Reject manifests with unsupported root types.
        with self.assertRaises(TypeError):
            list_manifest_meshes([])

    def test_missing_geometry_section_raises_value_error(self):
        # Reject manifests without a geometry section.
        with self.assertRaises(ValueError):
            list_manifest_meshes({})

    def test_invalid_geometry_type_raises_value_error(self):
        # Reject geometry sections that are not dictionaries.
        with self.assertRaises(ValueError):
            list_manifest_meshes({"geometry": []})

    def test_missing_mesh_registry_raises_value_error(self):
        # Reject geometry sections without a mesh collection.
        with self.assertRaises(ValueError):
            list_manifest_meshes({"geometry": {}})

    def test_invalid_mesh_registry_type_raises_value_error(self):
        # Reject mesh registries that are not lists.
        with self.assertRaises(ValueError):
            list_manifest_meshes({"geometry": {"meshes": {}}})

    def test_invalid_deformable_filter_raises_value_error(self):
        # Reject filter values that are not booleans.
        with self.assertRaises(ValueError):
            list_manifest_meshes(
                self.manifest,
                deformable="true",
            )

    def test_invalid_existing_mesh_record_raises_value_error(self):
        # Reject malformed records already present in the registry.
        self.manifest["geometry"]["meshes"].append(None)

        with self.assertRaises(ValueError):
            list_manifest_meshes(self.manifest)


if __name__ == "__main__":
    unittest.main()
