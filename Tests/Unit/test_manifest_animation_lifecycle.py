
import copy
import unittest

from ManifestAnimationManager import (
    register_manifest_animation,
    get_manifest_animation,
    list_manifest_animations,
)
from ManifestAnimationUpdater import update_manifest_animation
from ManifestAnimationReferenceQuery import (
    find_manifest_animation_references,
)
from ManifestAnimationUnregister import unregister_manifest_animation


def make_manifest():
    return {
        "animations": [],
        "assetVersioning": {
            "currentVersionId": None,
            "versions": [],
        },
    }


def make_animation(
    animation_id="AN_001",
    skeleton_id="SKL_001",
    source_file_id="SRC_001",
):
    return {
        "animationId": animation_id,
        "assetName": "AN_Warrior_Idle",
        "skeletonId": skeleton_id,
        "sourceFileId": source_file_id,
        "clipName": "Idle",
        "clip": {
            "startFrame": 0,
            "endFrame": 60,
            "frameRate": 30,
        },
        "loop": True,
        "rootMotion": {
            "mode": "InPlace",
            "rootBone": "Root",
            "extractTranslation": False,
            "extractRotation": False,
        },
    }


class TestManifestAnimationLifecycle(unittest.TestCase):

    # ---------------------------------------------------------
    # Registration
    # ---------------------------------------------------------

    def test_register_animation(self):
        manifest = make_manifest()

        result = register_manifest_animation(
            manifest,
            make_animation(),
        )

        self.assertEqual(result["animationId"], "AN_001")
        self.assertEqual(len(manifest["animations"]), 1)

    def test_register_preserves_optional_fields(self):
        manifest = make_manifest()
        animation = make_animation()
        animation["customMetadata"] = {"source": "AI"}

        register_manifest_animation(manifest, animation)

        self.assertEqual(
            manifest["animations"][0]["customMetadata"]["source"],
            "AI",
        )

    def test_register_preserves_clip_and_root_motion(self):
        manifest = make_manifest()
        animation = make_animation()

        register_manifest_animation(manifest, animation)

        stored = manifest["animations"][0]

        self.assertEqual(stored["clip"]["frameRate"], 30)
        self.assertEqual(stored["rootMotion"]["mode"], "InPlace")

    def test_register_duplicate_rejected(self):
        manifest = make_manifest()

        register_manifest_animation(manifest, make_animation())

        with self.assertRaises(ValueError):
            register_manifest_animation(manifest, make_animation())

    def test_register_missing_animation_id_rejected(self):
        manifest = make_manifest()
        animation = make_animation()
        del animation["animationId"]

        with self.assertRaises(ValueError):
            register_manifest_animation(manifest, animation)

    def test_register_missing_skeleton_id_rejected(self):
        manifest = make_manifest()
        animation = make_animation()
        del animation["skeletonId"]

        with self.assertRaises(ValueError):
            register_manifest_animation(manifest, animation)

    def test_register_missing_source_file_id_rejected(self):
        manifest = make_manifest()
        animation = make_animation()
        del animation["sourceFileId"]

        with self.assertRaises(ValueError):
            register_manifest_animation(manifest, animation)

    def test_register_invalid_record_rejected(self):
        with self.assertRaises(ValueError):
            register_manifest_animation(make_manifest(), [])

    def test_register_invalid_manifest_root(self):
        with self.assertRaises(TypeError):
            register_manifest_animation([], make_animation())

    def test_register_invalid_animation_registry(self):
        manifest = {"animations": {}}

        with self.assertRaises(ValueError):
            register_manifest_animation(manifest, make_animation())

    def test_register_returns_independent_copy(self):
        manifest = make_manifest()

        result = register_manifest_animation(
            manifest,
            make_animation(),
        )

        result["assetName"] = "Changed"

        self.assertEqual(
            manifest["animations"][0]["assetName"],
            "AN_Warrior_Idle",
        )

    def test_register_stores_independent_copy(self):
        manifest = make_manifest()
        animation = make_animation()

        register_manifest_animation(manifest, animation)

        animation["assetName"] = "Changed"

        self.assertEqual(
            manifest["animations"][0]["assetName"],
            "AN_Warrior_Idle",
        )

    # ---------------------------------------------------------
    # Retrieval and listing
    # ---------------------------------------------------------

    def test_get_existing_animation(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = get_manifest_animation(manifest, "AN_001")

        self.assertEqual(result["animationId"], "AN_001")

    def test_get_missing_animation(self):
        manifest = make_manifest()

        self.assertIsNone(
            get_manifest_animation(manifest, "AN_MISSING")
        )

    def test_get_invalid_id(self):
        with self.assertRaises(ValueError):
            get_manifest_animation(make_manifest(), "")

    def test_get_returns_independent_copy(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = get_manifest_animation(manifest, "AN_001")
        result["assetName"] = "Changed"

        self.assertEqual(
            manifest["animations"][0]["assetName"],
            "AN_Warrior_Idle",
        )

    def test_list_all_animations(self):
        manifest = make_manifest()

        register_manifest_animation(
            manifest,
            make_animation("AN_001", "SKL_001"),
        )
        register_manifest_animation(
            manifest,
            make_animation("AN_002", "SKL_002"),
        )

        result = list_manifest_animations(manifest)

        self.assertEqual(len(result), 2)

    def test_list_by_skeleton(self):
        manifest = make_manifest()

        register_manifest_animation(
            manifest,
            make_animation("AN_001", "SKL_001"),
        )
        register_manifest_animation(
            manifest,
            make_animation("AN_002", "SKL_002"),
        )

        result = list_manifest_animations(
            manifest,
            skeleton_id="SKL_001",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["animationId"], "AN_001")

    def test_list_empty_registry(self):
        self.assertEqual(
            list_manifest_animations(make_manifest()),
            [],
        )

    def test_list_invalid_skeleton_filter(self):
        with self.assertRaises(ValueError):
            list_manifest_animations(make_manifest(), "")

    # ---------------------------------------------------------
    # Updating
    # ---------------------------------------------------------

    def test_update_animation_field(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = update_manifest_animation(
            manifest,
            "AN_001",
            {"assetName": "AN_Warrior_Run"},
        )

        self.assertEqual(result["assetName"], "AN_Warrior_Run")

    def test_update_multiple_fields(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = update_manifest_animation(
            manifest,
            "AN_001",
            {
                "assetName": "AN_Warrior_Run",
                "loop": False,
            },
        )

        self.assertEqual(result["assetName"], "AN_Warrior_Run")
        self.assertFalse(result["loop"])

    def test_update_nested_clip_data(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = update_manifest_animation(
            manifest,
            "AN_001",
            {
                "clip": {
                    "startFrame": 10,
                    "endFrame": 90,
                    "frameRate": 60,
                },
            },
        )

        self.assertEqual(result["clip"]["startFrame"], 10)
        self.assertEqual(result["clip"]["endFrame"], 90)
        self.assertEqual(result["clip"]["frameRate"], 60)

    def test_update_nested_root_motion_data(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = update_manifest_animation(
            manifest,
            "AN_001",
            {
                "rootMotion": {
                    "mode": "RootMotion",
                    "rootBone": "Root",
                    "extractTranslation": True,
                    "extractRotation": True,
                },
            },
        )

        self.assertEqual(
            result["rootMotion"]["mode"],
            "RootMotion",
        )
        self.assertTrue(
            result["rootMotion"]["extractTranslation"]
        )

    def test_update_preserves_unmodified_fields(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = update_manifest_animation(
            manifest,
            "AN_001",
            {"loop": False},
        )

        self.assertEqual(result["skeletonId"], "SKL_001")
        self.assertEqual(result["sourceFileId"], "SRC_001")
        self.assertEqual(result["clipName"], "Idle")

    def test_update_rejects_id_change(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        with self.assertRaises(ValueError):
            update_manifest_animation(
                manifest,
                "AN_001",
                {"animationId": "AN_002"},
            )

    def test_update_missing_animation(self):
        with self.assertRaises(ValueError):
            update_manifest_animation(
                make_manifest(),
                "AN_MISSING",
                {"loop": False},
            )

    def test_update_invalid_payload(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        with self.assertRaises(ValueError):
            update_manifest_animation(
                manifest,
                "AN_001",
                [],
            )

    def test_update_invalid_id(self):
        with self.assertRaises(ValueError):
            update_manifest_animation(
                make_manifest(),
                "",
                {},
            )

    def test_update_returns_independent_copy(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = update_manifest_animation(
            manifest,
            "AN_001",
            {"loop": False},
        )

        result["assetName"] = "Changed"

        self.assertEqual(
            manifest["animations"][0]["assetName"],
            "AN_Warrior_Idle",
        )

    def test_update_is_atomic_on_invalid_record(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())
        original = copy.deepcopy(manifest)

        with self.assertRaises(ValueError):
            update_manifest_animation(
                manifest,
                "AN_001",
                {"skeletonId": ""},
            )

        self.assertEqual(manifest, original)

    # ---------------------------------------------------------
    # Reference query
    # ---------------------------------------------------------

    def test_find_version_snapshot_reference(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "animationIds": ["AN_001"],
            },
        })

        result = find_manifest_animation_references(
            manifest,
            "AN_001",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["section"],
            "assetVersioning.versions.snapshot",
        )
        self.assertEqual(result[0]["recordId"], "VER_001")
        self.assertEqual(result[0]["field"], "animationIds")

    def test_find_multiple_version_references(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {"animationIds": ["AN_001"]},
            },
            {
                "versionId": "VER_002",
                "snapshot": {"animationIds": ["AN_001"]},
            },
        ]

        result = find_manifest_animation_references(
            manifest,
            "AN_001",
        )

        self.assertEqual(len(result), 2)

    def test_find_no_references(self):
        result = find_manifest_animation_references(
            make_manifest(),
            "AN_001",
        )

        self.assertEqual(result, [])

    def test_reference_query_does_not_modify_manifest(self):
        manifest = make_manifest()
        original = copy.deepcopy(manifest)

        find_manifest_animation_references(manifest, "AN_001")

        self.assertEqual(manifest, original)

    def test_reference_query_invalid_id(self):
        with self.assertRaises(ValueError):
            find_manifest_animation_references(
                make_manifest(),
                "",
            )

    def test_reference_query_invalid_manifest_root(self):
        with self.assertRaises(TypeError):
            find_manifest_animation_references([], "AN_001")

    def test_reference_query_invalid_version_registry(self):
        manifest = {
            "assetVersioning": {
                "versions": {},
            },
        }

        with self.assertRaises(ValueError):
            find_manifest_animation_references(
                manifest,
                "AN_001",
            )

    def test_reference_query_invalid_snapshot(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": [],
        })

        with self.assertRaises(ValueError):
            find_manifest_animation_references(
                manifest,
                "AN_001",
            )

    def test_reference_query_invalid_animation_ids(self):
        manifest = make_manifest()
        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "animationIds": {},
            },
        })

        with self.assertRaises(ValueError):
            find_manifest_animation_references(
                manifest,
                "AN_001",
            )

    # ---------------------------------------------------------
    # Unregistration
    # ---------------------------------------------------------

    def test_unregister_unreferenced_animation(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = unregister_manifest_animation(
            manifest,
            "AN_001",
        )

        self.assertEqual(result["animations"], [])
        self.assertEqual(len(manifest["animations"]), 1)

    def test_unregister_referenced_animation_rejected(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "animationIds": ["AN_001"],
            },
        })

        with self.assertRaises(ValueError):
            unregister_manifest_animation(manifest, "AN_001")

    def test_unregister_historical_reference_rejected(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {"animationIds": ["AN_001"]},
            },
            {
                "versionId": "VER_002",
                "snapshot": {"animationIds": []},
            },
        ]

        with self.assertRaises(ValueError):
            unregister_manifest_animation(manifest, "AN_001")

    def test_unregister_missing_animation(self):
        with self.assertRaises(ValueError):
            unregister_manifest_animation(
                make_manifest(),
                "AN_MISSING",
            )

    def test_unregister_duplicate_animation_id(self):
        manifest = make_manifest()
        manifest["animations"] = [
            make_animation(),
            make_animation(),
        ]

        with self.assertRaises(ValueError):
            unregister_manifest_animation(manifest, "AN_001")

    def test_unregister_invalid_id(self):
        with self.assertRaises(ValueError):
            unregister_manifest_animation(make_manifest(), "")

    def test_unregister_invalid_manifest_root(self):
        with self.assertRaises(ValueError):
            unregister_manifest_animation([], "AN_001")

    def test_unregister_does_not_modify_original(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())
        original = copy.deepcopy(manifest)

        unregister_manifest_animation(manifest, "AN_001")

        self.assertEqual(manifest, original)

    def test_unregister_does_not_remove_source_file_reference(self):
        manifest = make_manifest()
        register_manifest_animation(manifest, make_animation())

        result = unregister_manifest_animation(manifest, "AN_001")

        # Unregistration changes only the animation registry.
        self.assertEqual(result["animations"], [])
        self.assertEqual(
            manifest["animations"][0]["sourceFileId"],
            "SRC_001",
        )


if __name__ == "__main__":
    unittest.main()
