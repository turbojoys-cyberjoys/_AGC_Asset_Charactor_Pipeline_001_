
import copy
import unittest

from ManifestTextureManager import (
    register_manifest_texture,
    get_manifest_texture,
    list_manifest_textures,
)
from ManifestTextureUpdater import update_manifest_texture
from ManifestTextureReferenceQuery import (
    find_manifest_texture_references,
)
from ManifestTextureUnregister import unregister_manifest_texture


def make_manifest():
    return {
        "textures": [],
        "materials": [],
        "assetVersioning": {
            "currentVersionId": None,
            "versions": [],
        },
    }


def make_texture(texture_id="TEX_001", channel="baseColor"):
    return {
        "textureId": texture_id,
        "assetName": "TEX_Test",
        "channel": channel,
        "path": "Textures/test.png",
        "resolution": [2048, 2048],
        "format": "PNG",
        "colorSpace": "sRGB",
    }


class TestManifestTextureLifecycle(unittest.TestCase):

    # ---------------------------------------------------------
    # Registration
    # ---------------------------------------------------------

    def test_register_texture(self):
        manifest = make_manifest()

        result = register_manifest_texture(
            manifest, make_texture()
        )

        self.assertEqual(result["textureId"], "TEX_001")
        self.assertEqual(len(manifest["textures"]), 1)

    def test_register_preserves_optional_fields(self):
        manifest = make_manifest()
        texture = make_texture()
        texture["customMetadata"] = {"source": "AI"}

        register_manifest_texture(manifest, texture)

        self.assertEqual(
            manifest["textures"][0]["customMetadata"]["source"],
            "AI",
        )

    def test_register_duplicate_rejected(self):
        manifest = make_manifest()

        register_manifest_texture(manifest, make_texture())

        with self.assertRaises(ValueError):
            register_manifest_texture(manifest, make_texture())

    def test_register_missing_id_rejected(self):
        manifest = make_manifest()

        with self.assertRaises(ValueError):
            register_manifest_texture(
                manifest,
                {"channel": "baseColor"},
            )

    def test_register_empty_id_rejected(self):
        manifest = make_manifest()
        texture = make_texture("")
        
        with self.assertRaises(ValueError):
            register_manifest_texture(manifest, texture)

    def test_register_non_dictionary_rejected(self):
        manifest = make_manifest()

        with self.assertRaises(ValueError):
            register_manifest_texture(manifest, [])

    def test_register_invalid_manifest_root(self):
        with self.assertRaises(TypeError):
            register_manifest_texture([], make_texture())

    def test_register_invalid_texture_registry(self):
        manifest = {"textures": {}}

        with self.assertRaises(ValueError):
            register_manifest_texture(manifest, make_texture())

    def test_register_returns_independent_copy(self):
        manifest = make_manifest()

        result = register_manifest_texture(
            manifest, make_texture()
        )

        result["assetName"] = "Changed"

        self.assertEqual(
            manifest["textures"][0]["assetName"],
            "TEX_Test",
        )

    def test_register_stores_independent_copy(self):
        manifest = make_manifest()
        texture = make_texture()

        register_manifest_texture(manifest, texture)

        texture["assetName"] = "Changed"

        self.assertEqual(
            manifest["textures"][0]["assetName"],
            "TEX_Test",
        )

    # ---------------------------------------------------------
    # Retrieval and listing
    # ---------------------------------------------------------

    def test_get_existing_texture(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = get_manifest_texture(manifest, "TEX_001")

        self.assertEqual(result["textureId"], "TEX_001")

    def test_get_missing_texture(self):
        manifest = make_manifest()

        self.assertIsNone(
            get_manifest_texture(manifest, "TEX_MISSING")
        )

    def test_get_invalid_id(self):
        with self.assertRaises(ValueError):
            get_manifest_texture(make_manifest(), "")

    def test_get_returns_independent_copy(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = get_manifest_texture(manifest, "TEX_001")
        result["assetName"] = "Changed"

        self.assertEqual(
            manifest["textures"][0]["assetName"],
            "TEX_Test",
        )

    def test_list_all_textures(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture("TEX_001"))
        register_manifest_texture(
            manifest, make_texture("TEX_002", "normal")
        )

        result = list_manifest_textures(manifest)

        self.assertEqual(len(result), 2)

    def test_list_by_channel(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture("TEX_001"))
        register_manifest_texture(
            manifest, make_texture("TEX_002", "normal")
        )

        result = list_manifest_textures(manifest, "normal")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["textureId"], "TEX_002")

    def test_list_empty_registry(self):
        self.assertEqual(
            list_manifest_textures(make_manifest()),
            [],
        )

    def test_list_invalid_channel(self):
        with self.assertRaises(ValueError):
            list_manifest_textures(make_manifest(), "")

    # ---------------------------------------------------------
    # Updating
    # ---------------------------------------------------------

    def test_update_texture_field(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = update_manifest_texture(
            manifest,
            "TEX_001",
            {"resolution": [4096, 4096]},
        )

        self.assertEqual(result["resolution"], [4096, 4096])

    def test_update_multiple_fields(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = update_manifest_texture(
            manifest,
            "TEX_001",
            {
                "resolution": [4096, 4096],
                "colorSpace": "Linear",
            },
        )

        self.assertEqual(result["resolution"], [4096, 4096])
        self.assertEqual(result["colorSpace"], "Linear")

    def test_update_nested_value(self):
        manifest = make_manifest()
        texture = make_texture()
        texture["customMetadata"] = {"source": "AI"}
        register_manifest_texture(manifest, texture)

        result = update_manifest_texture(
            manifest,
            "TEX_001",
            {"customMetadata": {"source": "Artist"}},
        )

        self.assertEqual(
            result["customMetadata"]["source"],
            "Artist",
        )

    def test_update_preserves_unmodified_fields(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = update_manifest_texture(
            manifest,
            "TEX_001",
            {"colorSpace": "Linear"},
        )

        self.assertEqual(result["channel"], "baseColor")
        self.assertEqual(result["path"], "Textures/test.png")

    def test_update_rejects_id_change(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        with self.assertRaises(ValueError):
            update_manifest_texture(
                manifest,
                "TEX_001",
                {"textureId": "TEX_002"},
            )

    def test_update_missing_texture(self):
        with self.assertRaises(ValueError):
            update_manifest_texture(
                make_manifest(),
                "TEX_MISSING",
                {"colorSpace": "Linear"},
            )

    def test_update_invalid_payload(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        with self.assertRaises(ValueError):
            update_manifest_texture(
                manifest,
                "TEX_001",
                [],
            )

    def test_update_invalid_id(self):
        with self.assertRaises(ValueError):
            update_manifest_texture(
                make_manifest(),
                "",
                {},
            )

    def test_update_returns_independent_copy(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = update_manifest_texture(
            manifest,
            "TEX_001",
            {"colorSpace": "Linear"},
        )

        result["assetName"] = "Changed"

        self.assertEqual(
            manifest["textures"][0]["assetName"],
            "TEX_Test",
        )

    def test_update_is_atomic_on_invalid_record(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())
        original = copy.deepcopy(manifest)

        with self.assertRaises(ValueError):
            update_manifest_texture(
                manifest,
                "TEX_001",
                {"textureId": ""},
            )

        self.assertEqual(manifest, original)

    # ---------------------------------------------------------
    # Reference query
    # ---------------------------------------------------------

    def test_find_material_texture_reference(self):
        manifest = make_manifest()
        manifest["materials"].append({
            "materialId": "MAT_001",
            "textureBindings": {
                "baseColor": "TEX_001",
            },
        })

        result = find_manifest_texture_references(
            manifest, "TEX_001"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["section"],
            "materials.textureBindings",
        )
        self.assertEqual(result[0]["recordId"], "MAT_001")
        self.assertEqual(
            result[0]["field"],
            "textureBindings.baseColor",
        )

    def test_find_multiple_material_channel_references(self):
        manifest = make_manifest()
        manifest["materials"].append({
            "materialId": "MAT_001",
            "textureBindings": {
                "baseColor": "TEX_001",
                "normal": "TEX_001",
            },
        })

        result = find_manifest_texture_references(
            manifest, "TEX_001"
        )

        self.assertEqual(len(result), 2)

    def test_find_version_snapshot_reference(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "textureIds": ["TEX_001"],
            },
        })

        result = find_manifest_texture_references(
            manifest, "TEX_001"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["recordId"], "VER_001")

    def test_find_current_and_historical_references(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {"textureIds": ["TEX_001"]},
            },
            {
                "versionId": "VER_002",
                "snapshot": {"textureIds": ["TEX_001"]},
            },
        ]

        result = find_manifest_texture_references(
            manifest, "TEX_001"
        )

        self.assertEqual(len(result), 2)

    def test_find_no_references(self):
        result = find_manifest_texture_references(
            make_manifest(), "TEX_001"
        )

        self.assertEqual(result, [])

    def test_reference_query_does_not_modify_manifest(self):
        manifest = make_manifest()
        original = copy.deepcopy(manifest)

        find_manifest_texture_references(manifest, "TEX_001")

        self.assertEqual(manifest, original)

    def test_reference_query_invalid_id(self):
        with self.assertRaises(ValueError):
            find_manifest_texture_references(
                make_manifest(), ""
            )

    def test_reference_query_invalid_manifest_root(self):
        with self.assertRaises(TypeError):
            find_manifest_texture_references([], "TEX_001")

    def test_reference_query_invalid_material_bindings(self):
        manifest = make_manifest()
        manifest["materials"].append({
            "materialId": "MAT_001",
            "textureBindings": [],
        })

        with self.assertRaises(ValueError):
            find_manifest_texture_references(
                manifest, "TEX_001"
            )

    def test_reference_query_invalid_snapshot(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": [],
        })

        with self.assertRaises(ValueError):
            find_manifest_texture_references(
                manifest, "TEX_001"
            )

    # ---------------------------------------------------------
    # Unregistration
    # ---------------------------------------------------------

    def test_unregister_unreferenced_texture(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())

        result = unregister_manifest_texture(
            manifest, "TEX_001"
        )

        self.assertEqual(result["textures"], [])
        self.assertEqual(len(manifest["textures"]), 1)

    def test_unregister_referenced_texture_rejected(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())
        manifest["materials"].append({
            "materialId": "MAT_001",
            "textureBindings": {
                "baseColor": "TEX_001",
            },
        })

        with self.assertRaises(ValueError):
            unregister_manifest_texture(manifest, "TEX_001")

    def test_unregister_historical_texture_reference_rejected(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())
        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "textureIds": ["TEX_001"],
            },
        })

        with self.assertRaises(ValueError):
            unregister_manifest_texture(manifest, "TEX_001")

    def test_unregister_missing_texture(self):
        with self.assertRaises(ValueError):
            unregister_manifest_texture(
                make_manifest(), "TEX_MISSING"
            )

    def test_unregister_duplicate_texture_id(self):
        manifest = make_manifest()
        manifest["textures"] = [
            make_texture(),
            make_texture(),
        ]

        with self.assertRaises(ValueError):
            unregister_manifest_texture(manifest, "TEX_001")

    def test_unregister_invalid_id(self):
        with self.assertRaises(ValueError):
            unregister_manifest_texture(make_manifest(), "")

    def test_unregister_invalid_manifest_root(self):
        with self.assertRaises(ValueError):
            unregister_manifest_texture([], "TEX_001")

    def test_unregister_does_not_modify_original(self):
        manifest = make_manifest()
        register_manifest_texture(manifest, make_texture())
        original = copy.deepcopy(manifest)

        unregister_manifest_texture(manifest, "TEX_001")

        self.assertEqual(manifest, original)

    def test_unregister_does_not_delete_physical_file(self):
        manifest = make_manifest()
        texture = make_texture()
        register_manifest_texture(manifest, texture)

        result = unregister_manifest_texture(
            manifest, "TEX_001"
        )

        # The unregister operation only changes manifest data.
        self.assertEqual(result["textures"], [])
        self.assertEqual(texture["path"], "Textures/test.png")


if __name__ == "__main__":
    unittest.main()
