
import copy
import unittest

from ManifestTargetManager import (
    register_manifest_target,
    get_manifest_target,
    list_manifest_targets,
)
from ManifestTargetUpdater import update_manifest_target
from ManifestTargetReferenceQuery import (
    find_manifest_target_references,
)
from ManifestTargetUnregister import unregister_manifest_target


def make_manifest():
    return {
        "targets": {},
        "exports": [],
    }


def make_target(
    enabled=True,
    export_profile="Unity_Generic",
    export_path="07_Engine/Unity",
):
    return {
        "enabled": enabled,
        "exportProfile": export_profile,
        "exportPath": export_path,
    }


def make_export(export_id="EXP_001", engine="Unity"):
    return {
        "exportId": export_id,
        "engine": engine,
        "exportProfile": "Unity_Generic",
        "files": [],
        "status": "Success",
    }


class TestManifestTargetLifecycle(unittest.TestCase):

    # ---------------------------------------------------------
    # Registration
    # ---------------------------------------------------------

    def test_register_target(self):
        manifest = make_manifest()

        result = register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        self.assertEqual(result["exportProfile"], "Unity_Generic")
        self.assertIn("Unity", manifest["targets"])

    def test_register_multiple_engine_targets(self):
        manifest = make_manifest()

        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        register_manifest_target(
            manifest,
            "Unreal",
            make_target(
                export_profile="Unreal_Character",
                export_path="07_Engine/Unreal",
            ),
        )

        self.assertEqual(len(manifest["targets"]), 2)

    def test_register_preserves_optional_fields(self):
        manifest = make_manifest()
        target = make_target()
        target["customMetadata"] = {"owner": "Pipeline"}

        register_manifest_target(manifest, "Unity", target)

        self.assertEqual(
            manifest["targets"]["Unity"]["customMetadata"]["owner"],
            "Pipeline",
        )

    def test_register_duplicate_engine_rejected(self):
        manifest = make_manifest()

        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        with self.assertRaises(ValueError):
            register_manifest_target(
                manifest,
                "Unity",
                make_target(),
            )

    def test_register_empty_engine_rejected(self):
        with self.assertRaises(ValueError):
            register_manifest_target(
                make_manifest(),
                "",
                make_target(),
            )

    def test_register_missing_enabled_rejected(self):
        target = make_target()
        del target["enabled"]

        with self.assertRaises(ValueError):
            register_manifest_target(
                make_manifest(),
                "Unity",
                target,
            )

    def test_register_invalid_enabled_rejected(self):
        target = make_target()
        target["enabled"] = "true"

        with self.assertRaises(ValueError):
            register_manifest_target(
                make_manifest(),
                "Unity",
                target,
            )

    def test_register_missing_export_profile_rejected(self):
        target = make_target()
        del target["exportProfile"]

        with self.assertRaises(ValueError):
            register_manifest_target(
                make_manifest(),
                "Unity",
                target,
            )

    def test_register_missing_export_path_rejected(self):
        target = make_target()
        del target["exportPath"]

        with self.assertRaises(ValueError):
            register_manifest_target(
                make_manifest(),
                "Unity",
                target,
            )

    def test_register_non_dictionary_record_rejected(self):
        with self.assertRaises(ValueError):
            register_manifest_target(
                make_manifest(),
                "Unity",
                [],
            )

    def test_register_invalid_manifest_root(self):
        with self.assertRaises(TypeError):
            register_manifest_target(
                [],
                "Unity",
                make_target(),
            )

    def test_register_invalid_target_registry(self):
        manifest = {"targets": []}

        with self.assertRaises(ValueError):
            register_manifest_target(
                manifest,
                "Unity",
                make_target(),
            )

    def test_register_returns_independent_copy(self):
        manifest = make_manifest()

        result = register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result["exportProfile"] = "Changed"

        self.assertEqual(
            manifest["targets"]["Unity"]["exportProfile"],
            "Unity_Generic",
        )

    def test_register_stores_independent_copy(self):
        manifest = make_manifest()
        target = make_target()

        register_manifest_target(manifest, "Unity", target)

        target["exportProfile"] = "Changed"

        self.assertEqual(
            manifest["targets"]["Unity"]["exportProfile"],
            "Unity_Generic",
        )

    # ---------------------------------------------------------
    # Retrieval and listing
    # ---------------------------------------------------------

    def test_get_existing_target(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = get_manifest_target(manifest, "Unity")

        self.assertEqual(result["exportProfile"], "Unity_Generic")

    def test_get_missing_target(self):
        self.assertIsNone(
            get_manifest_target(make_manifest(), "Unity")
        )

    def test_get_invalid_engine(self):
        with self.assertRaises(ValueError):
            get_manifest_target(make_manifest(), "")

    def test_get_returns_independent_copy(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = get_manifest_target(manifest, "Unity")
        result["exportProfile"] = "Changed"

        self.assertEqual(
            manifest["targets"]["Unity"]["exportProfile"],
            "Unity_Generic",
        )

    def test_list_all_targets(self):
        manifest = make_manifest()

        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        register_manifest_target(
            manifest,
            "Unreal",
            make_target(
                export_profile="Unreal_Character",
                export_path="07_Engine/Unreal",
            ),
        )

        result = list_manifest_targets(manifest)

        self.assertEqual(len(result), 2)

    def test_list_enabled_targets(self):
        manifest = make_manifest()

        register_manifest_target(
            manifest,
            "Unity",
            make_target(enabled=True),
        )
        register_manifest_target(
            manifest,
            "Unreal",
            make_target(
                enabled=False,
                export_profile="Unreal_Character",
                export_path="07_Engine/Unreal",
            ),
        )

        result = list_manifest_targets(manifest, enabled=True)

        self.assertEqual(list(result.keys()), ["Unity"])

    def test_list_disabled_targets(self):
        manifest = make_manifest()

        register_manifest_target(
            manifest,
            "Unity",
            make_target(enabled=True),
        )
        register_manifest_target(
            manifest,
            "Unreal",
            make_target(
                enabled=False,
                export_profile="Unreal_Character",
                export_path="07_Engine/Unreal",
            ),
        )

        result = list_manifest_targets(manifest, enabled=False)

        self.assertEqual(list(result.keys()), ["Unreal"])

    def test_list_empty_registry(self):
        self.assertEqual(
            list_manifest_targets(make_manifest()),
            {},
        )

    def test_list_invalid_enabled_filter(self):
        with self.assertRaises(ValueError):
            list_manifest_targets(make_manifest(), enabled="true")

    def test_list_returns_independent_copies(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = list_manifest_targets(manifest)
        result["Unity"]["exportProfile"] = "Changed"

        self.assertEqual(
            manifest["targets"]["Unity"]["exportProfile"],
            "Unity_Generic",
        )

    # ---------------------------------------------------------
    # Updating
    # ---------------------------------------------------------

    def test_update_target_field(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = update_manifest_target(
            manifest,
            "Unity",
            {"exportProfile": "Unity_Custom"},
        )

        self.assertEqual(result["exportProfile"], "Unity_Custom")

    def test_update_multiple_fields(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = update_manifest_target(
            manifest,
            "Unity",
            {
                "enabled": False,
                "exportProfile": "Unity_Custom",
                "exportPath": "Custom/Unity",
            },
        )

        self.assertFalse(result["enabled"])
        self.assertEqual(result["exportProfile"], "Unity_Custom")
        self.assertEqual(result["exportPath"], "Custom/Unity")

    def test_update_preserves_unmodified_fields(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = update_manifest_target(
            manifest,
            "Unity",
            {"enabled": False},
        )

        self.assertEqual(result["exportProfile"], "Unity_Generic")
        self.assertEqual(result["exportPath"], "07_Engine/Unity")

    def test_update_nested_custom_metadata(self):
        manifest = make_manifest()
        target = make_target()
        target["customMetadata"] = {"settings": {"quality": "High"}}

        register_manifest_target(manifest, "Unity", target)

        result = update_manifest_target(
            manifest,
            "Unity",
            {
                "customMetadata": {
                    "settings": {"quality": "Low"},
                },
            },
        )

        self.assertEqual(
            result["customMetadata"]["settings"]["quality"],
            "Low",
        )

    def test_update_missing_target(self):
        with self.assertRaises(ValueError):
            update_manifest_target(
                make_manifest(),
                "Unity",
                {"enabled": False},
            )

    def test_update_invalid_payload(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        with self.assertRaises(ValueError):
            update_manifest_target(manifest, "Unity", [])

    def test_update_invalid_engine(self):
        with self.assertRaises(ValueError):
            update_manifest_target(
                make_manifest(),
                "",
                {},
            )

    def test_update_invalid_merged_record(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        original = copy.deepcopy(manifest)

        with self.assertRaises(ValueError):
            update_manifest_target(
                manifest,
                "Unity",
                {"enabled": "yes"},
            )

        self.assertEqual(manifest, original)

    def test_update_returns_independent_copy(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = update_manifest_target(
            manifest,
            "Unity",
            {"enabled": False},
        )

        result["exportProfile"] = "Changed"

        self.assertEqual(
            manifest["targets"]["Unity"]["exportProfile"],
            "Unity_Generic",
        )

    # ---------------------------------------------------------
    # Reference query
    # ---------------------------------------------------------

    def test_find_export_reference(self):
        manifest = make_manifest()
        manifest["exports"].append(make_export())

        result = find_manifest_target_references(
            manifest,
            "Unity",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["section"], "exports")
        self.assertEqual(result[0]["recordId"], "EXP_001")
        self.assertEqual(result[0]["field"], "engine")

    def test_find_multiple_export_references(self):
        manifest = make_manifest()
        manifest["exports"] = [
            make_export("EXP_001", "Unity"),
            make_export("EXP_002", "Unity"),
            make_export("EXP_003", "Unreal"),
        ]

        result = find_manifest_target_references(
            manifest,
            "Unity",
        )

        self.assertEqual(len(result), 2)

    def test_find_no_export_references(self):
        manifest = make_manifest()
        manifest["exports"].append(make_export(engine="Unreal"))

        result = find_manifest_target_references(
            manifest,
            "Unity",
        )

        self.assertEqual(result, [])

    def test_reference_query_does_not_modify_manifest(self):
        manifest = make_manifest()
        manifest["exports"].append(make_export())
        original = copy.deepcopy(manifest)

        find_manifest_target_references(manifest, "Unity")

        self.assertEqual(manifest, original)

    def test_reference_query_invalid_engine(self):
        with self.assertRaises(ValueError):
            find_manifest_target_references(
                make_manifest(),
                "",
            )

    def test_reference_query_invalid_manifest_root(self):
        with self.assertRaises(TypeError):
            find_manifest_target_references([], "Unity")

    def test_reference_query_invalid_exports_registry(self):
        manifest = {"exports": {}}

        with self.assertRaises(ValueError):
            find_manifest_target_references(manifest, "Unity")

    def test_reference_query_invalid_export_record(self):
        manifest = make_manifest()
        manifest["exports"].append([])

        with self.assertRaises(ValueError):
            find_manifest_target_references(manifest, "Unity")

    def test_reference_query_missing_export_id(self):
        manifest = make_manifest()
        manifest["exports"].append({
            "engine": "Unity",
        })

        with self.assertRaises(ValueError):
            find_manifest_target_references(manifest, "Unity")

    def test_reference_query_missing_engine(self):
        manifest = make_manifest()
        manifest["exports"].append({
            "exportId": "EXP_001",
        })

        with self.assertRaises(ValueError):
            find_manifest_target_references(manifest, "Unity")

    # ---------------------------------------------------------
    # Unregistration
    # ---------------------------------------------------------

    def test_unregister_unreferenced_target(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )

        result = unregister_manifest_target(manifest, "Unity")

        self.assertNotIn("Unity", result["targets"])
        self.assertIn("Unity", manifest["targets"])

    def test_unregister_referenced_target_rejected(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        manifest["exports"].append(make_export())

        with self.assertRaises(ValueError):
            unregister_manifest_target(manifest, "Unity")

    def test_unregister_target_with_other_engine_export(self):
        manifest = make_manifest()

        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        register_manifest_target(
            manifest,
            "Unreal",
            make_target(
                export_profile="Unreal_Character",
                export_path="07_Engine/Unreal",
            ),
        )

        manifest["exports"].append(
            make_export(engine="Unreal")
        )

        result = unregister_manifest_target(manifest, "Unity")

        self.assertNotIn("Unity", result["targets"])
        self.assertIn("Unreal", result["targets"])

    def test_unregister_missing_target(self):
        with self.assertRaises(ValueError):
            unregister_manifest_target(make_manifest(), "Unity")

    def test_unregister_invalid_engine(self):
        with self.assertRaises(ValueError):
            unregister_manifest_target(make_manifest(), "")

    def test_unregister_invalid_manifest_root(self):
        with self.assertRaises(ValueError):
            unregister_manifest_target([], "Unity")

    def test_unregister_does_not_modify_original(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        original = copy.deepcopy(manifest)

        unregister_manifest_target(manifest, "Unity")

        self.assertEqual(manifest, original)

    def test_unregister_does_not_modify_export_records(self):
        manifest = make_manifest()
        register_manifest_target(
            manifest,
            "Unity",
            make_target(),
        )
        manifest["exports"].append(make_export())

        original_exports = copy.deepcopy(manifest["exports"])

        with self.assertRaises(ValueError):
            unregister_manifest_target(manifest, "Unity")

        self.assertEqual(manifest["exports"], original_exports)


if __name__ == "__main__":
    unittest.main()
