
import copy
import unittest

from ManifestMaterialManager import (
    register_manifest_material,
    get_manifest_material,
    list_manifest_materials,
)
from ManifestMaterialUpdater import update_manifest_material
from ManifestMaterialReferenceQuery import (
    find_manifest_material_references,
)
from ManifestMaterialUnregister import unregister_manifest_material


class TestManifestMaterialLifecycle(unittest.TestCase):

    def setUp(self):
        # Create a manifest with an empty material registry.
        self.manifest = {
            "metadata": {},
            "files": [],
            "materials": [],
            "geometry": {
                "meshes": []
            },
            "assetVersioning": {
                "currentVersionId": None,
                "versions": []
            }
        }

        # Prepare a representative PBR material record.
        self.material = {
            "materialId": "MAT_ARMOR",
            "materialName": "Armor",
            "shaderModel": "MetallicRoughness",
            "metallic": 0.8,
            "roughness": 0.4,
            "customMetadata": {
                "source": "Artist"
            }
        }

    # ---------------------------------------------------------
    # Material Manager
    # ---------------------------------------------------------

    def test_register_material(self):
        # Register a material record.
        result = register_manifest_material(
            self.manifest,
            self.material
        )

        # Verify that the record was registered.
        self.assertEqual(len(self.manifest["materials"]), 1)
        self.assertEqual(result["materialId"], "MAT_ARMOR")

    def test_register_preserves_optional_fields(self):
        # Register a material containing additional properties.
        register_manifest_material(self.manifest, self.material)

        # Verify that all supplied fields are preserved.
        self.assertEqual(
            self.manifest["materials"][0],
            self.material
        )

    def test_register_rejects_duplicate_id(self):
        # Register the first material.
        register_manifest_material(self.manifest, self.material)

        # Reject a second material with the same ID.
        with self.assertRaises(ValueError):
            register_manifest_material(self.manifest, self.material)

    def test_register_rejects_non_dictionary_record(self):
        # Reject a material record with the wrong type.
        with self.assertRaises(TypeError):
            register_manifest_material(self.manifest, [])

    def test_register_rejects_missing_id(self):
        # Reject a material without its required ID.
        with self.assertRaises(ValueError):
            register_manifest_material(
                self.manifest,
                {"materialName": "Armor"}
            )

    def test_register_rejects_empty_id(self):
        # Reject an empty material ID.
        with self.assertRaises(ValueError):
            register_manifest_material(
                self.manifest,
                {"materialId": ""}
            )

    def test_register_isolates_input_and_return_values(self):
        # Register the material.
        result = register_manifest_material(
            self.manifest,
            self.material
        )

        # Modify both the original input and returned copy.
        self.material["customMetadata"]["source"] = "Changed"
        result["customMetadata"]["source"] = "AlsoChanged"

        # Verify that the stored record remains independent.
        self.assertEqual(
            self.manifest["materials"][0]["customMetadata"]["source"],
            "Artist"
        )

    def test_get_existing_material(self):
        # Register a material before querying it.
        register_manifest_material(self.manifest, self.material)

        # Retrieve the material by ID.
        result = get_manifest_material(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the correct record is returned.
        self.assertEqual(result, self.material)

    def test_get_missing_material_returns_none(self):
        # Query a material that does not exist.
        result = get_manifest_material(
            self.manifest,
            "MAT_MISSING"
        )

        # Verify that None is returned.
        self.assertIsNone(result)

    def test_get_rejects_invalid_id(self):
        # Reject an invalid query ID.
        with self.assertRaises(ValueError):
            get_manifest_material(self.manifest, "")

        with self.assertRaises(ValueError):
            get_manifest_material(self.manifest, 123)

    def test_get_returns_independent_copy(self):
        # Register and retrieve a material.
        register_manifest_material(self.manifest, self.material)
        result = get_manifest_material(self.manifest, "MAT_ARMOR")

        # Modify the returned record.
        result["customMetadata"]["source"] = "Changed"

        # Verify that the registry remains unchanged.
        self.assertEqual(
            self.manifest["materials"][0]["customMetadata"]["source"],
            "Artist"
        )

    def test_list_materials(self):
        # Register two materials.
        register_manifest_material(self.manifest, self.material)
        register_manifest_material(
            self.manifest,
            {
                "materialId": "MAT_CLOTH",
                "materialName": "Cloth"
            }
        )

        # Retrieve the material collection.
        result = list_manifest_materials(self.manifest)

        # Verify that both materials are returned.
        self.assertEqual(len(result), 2)
        self.assertEqual(
            [item["materialId"] for item in result],
            ["MAT_ARMOR", "MAT_CLOTH"]
        )

    def test_list_returns_independent_copies(self):
        # Register a material.
        register_manifest_material(self.manifest, self.material)

        # Retrieve and modify the returned collection.
        result = list_manifest_materials(self.manifest)
        result[0]["customMetadata"]["source"] = "Changed"
        result.clear()

        # Verify that the registry remains unchanged.
        self.assertEqual(len(self.manifest["materials"]), 1)
        self.assertEqual(
            self.manifest["materials"][0]["customMetadata"]["source"],
            "Artist"
        )

    def test_invalid_material_registry(self):
        # Reject a manifest with a missing material registry.
        with self.assertRaises(ValueError):
            list_manifest_materials({})

        # Reject a material registry with the wrong type.
        with self.assertRaises(ValueError):
            list_manifest_materials({"materials": {}})

        # Reject a manifest root with the wrong type.
        with self.assertRaises(TypeError):
            list_manifest_materials([])

    # ---------------------------------------------------------
    # Material Updater
    # ---------------------------------------------------------

    def test_update_material_name(self):
        # Register a material and update its name.
        register_manifest_material(self.manifest, self.material)

        result = update_manifest_material(
            self.manifest,
            "MAT_ARMOR",
            {"materialName": "Steel Armor"}
        )

        # Verify that the updated name is stored and returned.
        self.assertEqual(result["materialName"], "Steel Armor")
        self.assertEqual(
            self.manifest["materials"][0]["materialName"],
            "Steel Armor"
        )

    def test_update_multiple_fields(self):
        # Register a material and update several properties.
        register_manifest_material(self.manifest, self.material)

        result = update_manifest_material(
            self.manifest,
            "MAT_ARMOR",
            {
                "metallic": 1.0,
                "roughness": 0.2,
                "shaderModel": "CustomPBR"
            }
        )

        # Verify that all requested properties were updated.
        self.assertEqual(result["metallic"], 1.0)
        self.assertEqual(result["roughness"], 0.2)
        self.assertEqual(result["shaderModel"], "CustomPBR")

    def test_update_preserves_unchanged_fields(self):
        # Register and update a material.
        register_manifest_material(self.manifest, self.material)

        update_manifest_material(
            self.manifest,
            "MAT_ARMOR",
            {"roughness": 0.6}
        )

        # Verify that unrelated properties remain unchanged.
        stored = self.manifest["materials"][0]
        self.assertEqual(stored["materialName"], "Armor")
        self.assertEqual(stored["metallic"], 0.8)

    def test_update_supports_nested_metadata(self):
        # Register a material and update nested metadata.
        register_manifest_material(self.manifest, self.material)

        update_manifest_material(
            self.manifest,
            "MAT_ARMOR",
            {
                "customMetadata": {
                    "source": "Pipeline",
                    "revision": 2
                }
            }
        )

        # Verify that nested metadata is replaced as supplied.
        self.assertEqual(
            self.manifest["materials"][0]["customMetadata"],
            {
                "source": "Pipeline",
                "revision": 2
            }
        )

    def test_update_rejects_immutable_id(self):
        # Register a material.
        register_manifest_material(self.manifest, self.material)

        # Prevent changes to its identity.
        with self.assertRaises(ValueError):
            update_manifest_material(
                self.manifest,
                "MAT_ARMOR",
                {"materialId": "MAT_NEW"}
            )

    def test_update_rejects_invalid_payload(self):
        # Register a material.
        register_manifest_material(self.manifest, self.material)

        # Reject a payload with the wrong type.
        with self.assertRaises(TypeError):
            update_manifest_material(
                self.manifest,
                "MAT_ARMOR",
                []
            )

    def test_update_rejects_missing_material(self):
        # Reject updates for an unknown material.
        with self.assertRaises(ValueError):
            update_manifest_material(
                self.manifest,
                "MAT_MISSING",
                {"roughness": 0.5}
            )

    def test_update_rejects_invalid_material_id(self):
        # Reject an invalid requested material ID.
        with self.assertRaises(ValueError):
            update_manifest_material(
                self.manifest,
                "",
                {"roughness": 0.5}
            )

    def test_invalid_update_does_not_modify_manifest(self):
        # Register a material and preserve its original state.
        register_manifest_material(self.manifest, self.material)
        original = copy.deepcopy(self.manifest)

        # Attempt to invalidate a required field.
        with self.assertRaises(ValueError):
            update_manifest_material(
                self.manifest,
                "MAT_ARMOR",
                {"materialId": ""}
            )

        # Verify that the manifest remains unchanged.
        self.assertEqual(self.manifest, original)

    def test_update_returns_independent_copy(self):
        # Register and update a material.
        register_manifest_material(self.manifest, self.material)

        result = update_manifest_material(
            self.manifest,
            "MAT_ARMOR",
            {"roughness": 0.5}
        )

        # Modify the returned record.
        result["customMetadata"]["source"] = "Changed"

        # Verify that the stored record remains unchanged.
        self.assertEqual(
            self.manifest["materials"][0]["customMetadata"]["source"],
            "Artist"
        )

    # ---------------------------------------------------------
    # Material Reference Query
    # ---------------------------------------------------------

    def test_find_mesh_assignment_reference(self):
        # Add a mesh assignment referencing the material.
        self.manifest["geometry"]["meshes"].append({
            "meshId": "MSH_BODY",
            "materialAssignments": [
                {"materialId": "MAT_ARMOR"}
            ]
        })

        # Find the material references.
        result = find_manifest_material_references(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the mesh reference is reported.
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], {
            "section": "geometry.meshes.materialAssignments",
            "recordId": "MSH_BODY",
            "field": "materialId"
        })

    def test_find_version_snapshot_reference(self):
        # Add a historical version referencing the material.
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "materialIds": ["MAT_ARMOR"]
            }
        })

        # Find the material references.
        result = find_manifest_material_references(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the historical reference is reported.
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["recordId"], "VER_001")
        self.assertEqual(result[0]["field"], "materialIds")

    def test_find_multiple_references(self):
        # Add current and historical references.
        self.manifest["geometry"]["meshes"].append({
            "meshId": "MSH_BODY",
            "materialAssignments": [
                {"materialId": "MAT_ARMOR"},
                {"materialId": "MAT_ARMOR"}
            ]
        })
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "materialIds": ["MAT_ARMOR"]
            }
        })

        # Find all matching references.
        result = find_manifest_material_references(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that repeated and historical references are preserved.
        self.assertEqual(len(result), 3)

    def test_find_unreferenced_material(self):
        # Query a material that is not referenced.
        result = find_manifest_material_references(
            self.manifest,
            "MAT_UNUSED"
        )

        # Verify that an empty list is returned.
        self.assertEqual(result, [])

    def test_reference_query_does_not_modify_manifest(self):
        # Add a material reference and preserve the manifest.
        self.manifest["geometry"]["meshes"].append({
            "meshId": "MSH_BODY",
            "materialAssignments": [
                {"materialId": "MAT_ARMOR"}
            ]
        })
        original = copy.deepcopy(self.manifest)

        # Run the reference query.
        find_manifest_material_references(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the manifest remains unchanged.
        self.assertEqual(self.manifest, original)

    def test_reference_query_rejects_invalid_root_and_id(self):
        # Reject an invalid manifest root.
        with self.assertRaises(ValueError):
            find_manifest_material_references([], "MAT_ARMOR")

        # Reject an invalid material ID.
        with self.assertRaises(ValueError):
            find_manifest_material_references(self.manifest, "")

    def test_reference_query_rejects_malformed_mesh_assignments(self):
        # Reject a malformed mesh collection.
        with self.assertRaises(ValueError):
            find_manifest_material_references(
                {"geometry": {"meshes": {}}},
                "MAT_ARMOR"
            )

        # Reject a malformed assignment collection.
        with self.assertRaises(ValueError):
            find_manifest_material_references(
                {
                    "geometry": {
                        "meshes": [{
                            "meshId": "MSH_BODY",
                            "materialAssignments": {}
                        }]
                    }
                },
                "MAT_ARMOR"
            )

    def test_reference_query_rejects_invalid_assignment_record(self):
        # Reject an assignment that is not an object.
        with self.assertRaises(ValueError):
            find_manifest_material_references(
                {
                    "geometry": {
                        "meshes": [{
                            "meshId": "MSH_BODY",
                            "materialAssignments": ["MAT_ARMOR"]
                        }]
                    }
                },
                "MAT_ARMOR"
            )

    def test_reference_query_rejects_invalid_assignment_id(self):
        # Reject an empty material ID in an assignment.
        with self.assertRaises(ValueError):
            find_manifest_material_references(
                {
                    "geometry": {
                        "meshes": [{
                            "meshId": "MSH_BODY",
                            "materialAssignments": [
                                {"materialId": ""}
                            ]
                        }]
                    }
                },
                "MAT_ARMOR"
            )

    def test_reference_query_rejects_malformed_version_snapshot(self):
        # Reject a malformed snapshot material ID collection.
        with self.assertRaises(ValueError):
            find_manifest_material_references(
                {
                    "assetVersioning": {
                        "versions": [{
                            "versionId": "VER_001",
                            "snapshot": {
                                "materialIds": "MAT_ARMOR"
                            }
                        }]
                    }
                },
                "MAT_ARMOR"
            )

    # ---------------------------------------------------------
    # Material Unregister
    # ---------------------------------------------------------

    def test_unregister_unreferenced_material(self):
        # Register a material and remove it.
        register_manifest_material(self.manifest, self.material)

        result = unregister_manifest_material(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the material was removed.
        self.assertEqual(result["materials"], [])

    def test_unregister_preserves_other_materials(self):
        # Register two materials.
        register_manifest_material(self.manifest, self.material)
        register_manifest_material(
            self.manifest,
            {
                "materialId": "MAT_CLOTH",
                "materialName": "Cloth"
            }
        )

        # Remove only the armor material.
        result = unregister_manifest_material(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the unrelated material remains.
        self.assertEqual(
            [item["materialId"] for item in result["materials"]],
            ["MAT_CLOTH"]
        )

    def test_unregister_returns_independent_manifest(self):
        # Register and unregister a material.
        register_manifest_material(self.manifest, self.material)

        result = unregister_manifest_material(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the returned manifest is independent.
        self.assertIsNot(result, self.manifest)
        self.assertIsNot(result["materials"], self.manifest["materials"])

    def test_unregister_does_not_modify_original_manifest(self):
        # Register a material and preserve the original manifest.
        register_manifest_material(self.manifest, self.material)
        original = copy.deepcopy(self.manifest)

        # Run the unregister operation.
        unregister_manifest_material(
            self.manifest,
            "MAT_ARMOR"
        )

        # Verify that the original manifest remains unchanged.
        self.assertEqual(self.manifest, original)

    def test_unregister_rejects_mesh_reference(self):
        # Register a material and add a mesh assignment.
        register_manifest_material(self.manifest, self.material)
        self.manifest["geometry"]["meshes"].append({
            "meshId": "MSH_BODY",
            "materialAssignments": [
                {"materialId": "MAT_ARMOR"}
            ]
        })

        # Prevent removal while a mesh references the material.
        with self.assertRaises(ValueError):
            unregister_manifest_material(
                self.manifest,
                "MAT_ARMOR"
            )

    def test_unregister_rejects_historical_reference(self):
        # Register a material and add a historical reference.
        register_manifest_material(self.manifest, self.material)
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "materialIds": ["MAT_ARMOR"]
            }
        })

        # Prevent removal while version history references the material.
        with self.assertRaises(ValueError):
            unregister_manifest_material(
                self.manifest,
                "MAT_ARMOR"
            )

    def test_unregister_rejects_missing_material(self):
        # Reject removal of a material that does not exist.
        with self.assertRaises(ValueError):
            unregister_manifest_material(
                self.manifest,
                "MAT_MISSING"
            )

    def test_unregister_rejects_duplicate_material_id(self):
        # Register a material and add a duplicate record.
        register_manifest_material(self.manifest, self.material)
        self.manifest["materials"].append(
            copy.deepcopy(self.manifest["materials"][0])
        )

        # Reject ambiguous removal.
        with self.assertRaises(ValueError):
            unregister_manifest_material(
                self.manifest,
                "MAT_ARMOR"
            )

    def test_unregister_rejects_invalid_arguments(self):
        # Reject an invalid manifest root.
        with self.assertRaises(ValueError):
            unregister_manifest_material([], "MAT_ARMOR")

        # Reject an invalid material ID.
        with self.assertRaises(ValueError):
            unregister_manifest_material(self.manifest, "")


if __name__ == "__main__":
    unittest.main()
