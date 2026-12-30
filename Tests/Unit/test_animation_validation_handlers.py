
import copy
import unittest

from Pipeline.Validation.AnimationValidationHandlers import (
    register_animation_validation_handlers,
    validate_animation_clip_timing,
    validate_animation_manifest_consistency,
    validate_animation_root_motion,
)
from Pipeline.Validation.ValidationRule import ValidationRule


class FakeValidationService:

    def __init__(self):
        self.handlers = {}

    def register_handler(self, name, handler):
        if name in self.handlers:
            raise ValueError(
                "Handler already registered: {}".format(name)
            )

        self.handlers[name] = handler


class TestAnimationManifestConsistency(unittest.TestCase):

    def setUp(self):
        # Create a rule matching Animation.json.
        self.rule = ValidationRule(
            rule_id="ANIM_MANIFEST_CONSISTENT",
            category="Animation",
            validator="ValidateAnimationManifestConsistency",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a representative animation manifest.
        self.manifest = {
            "files": [
                {
                    "fileId": "FILE_ANIMATION",
                    "role": "Animation",
                    "path": "05_Animation/idle.fbx",
                    "format": "fbx",
                },
                {
                    "fileId": "FILE_SKELETON",
                    "role": "Skeleton",
                    "path": "04_Rigging/skeleton.fbx",
                    "format": "fbx",
                },
            ],
            "rig": {
                "skeletons": [
                    {
                        "skeletonId": "SKL_HUMANOID",
                        "skeletonName": "Humanoid",
                        "skeletonType": "Humanoid_2",
                        "sourceFileId": "FILE_SKELETON",
                    }
                ]
            },
            "animations": [
                {
                    "animationId": "AN_IDLE",
                    "assetName": "Idle",
                    "skeletonId": "SKL_HUMANOID",
                    "sourceFileId": "FILE_ANIMATION",
                }
            ],
            "assetVersioning": {
                "versions": [],
            },
        }

        # Supply the manifest through the validation context.
        self.context = {
            "manifest": self.manifest,
        }

    def validate(self, context=None):
        # Execute the animation manifest consistency handler.
        return validate_animation_manifest_consistency(
            None,
            self.rule,
            self.context if context is None else context,
        )

    def test_valid_animation_manifest_passes(self):
        # A valid animation and its references should pass.
        result = self.validate()

        self.assertEqual(result.status, "passed")
        self.assertIn("1 animation record(s)", result.message)

    def test_missing_animation_section_is_skipped(self):
        # A character may not have entered the animation stage yet.
        manifest = {
            "files": [],
        }

        result = self.validate({"manifest": manifest})

        self.assertEqual(result.status, "skipped")

    def test_empty_animation_registry_is_skipped(self):
        # An empty registry has no animation records to validate.
        self.manifest["animations"] = []

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_non_list_animation_registry_fails(self):
        # Reject an invalid animation registry container.
        self.manifest["animations"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("animations must be a list", result.message)

    def test_non_dictionary_animation_record_fails(self):
        # Every animation registry entry must be an object.
        self.manifest["animations"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_missing_animation_id_fails(self):
        # Require a stable animation identifier.
        del self.manifest["animations"][0]["animationId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("animationId", result.message)

    def test_empty_asset_name_fails(self):
        # Require a descriptive asset name.
        self.manifest["animations"][0]["assetName"] = " "

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("assetName", result.message)

    def test_missing_skeleton_id_fails(self):
        # Every animation must identify its associated skeleton.
        del self.manifest["animations"][0]["skeletonId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("skeletonId", result.message)

    def test_missing_source_file_id_fails(self):
        # Every animation must identify its source file.
        del self.manifest["animations"][0]["sourceFileId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("sourceFileId", result.message)

    def test_duplicate_animation_ids_fail(self):
        # Duplicate logical animation identities are not permitted.
        duplicate = copy.deepcopy(self.manifest["animations"][0])
        self.manifest["animations"].append(duplicate)

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate animationId", result.message)

    def test_missing_file_registry_fails(self):
        # Animation source references require the central file registry.
        del self.manifest["files"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("files must be a list", result.message)

    def test_unknown_source_file_fails(self):
        # Reject an animation referencing an unregistered file.
        self.manifest["animations"][0]["sourceFileId"] = "FILE_UNKNOWN"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unknown source file ID", result.message)

    def test_non_dictionary_file_record_fails(self):
        # File registry entries must be objects.
        self.manifest["files"][0] = "invalid"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_duplicate_file_ids_fail(self):
        # Duplicate file IDs make animation source resolution ambiguous.
        duplicate = copy.deepcopy(self.manifest["files"][0])
        self.manifest["files"].append(duplicate)

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate fileId", result.message)

    def test_missing_rig_section_fails_when_animations_exist(self):
        # Animation records require an existing skeleton registry.
        del self.manifest["rig"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("rig must be a dictionary", result.message)

    def test_missing_skeleton_registry_fails(self):
        # Require the skeleton registry when animations exist.
        self.manifest["rig"].pop("skeletons")

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("rig.skeletons must be a list", result.message)

    def test_unknown_skeleton_reference_fails(self):
        # Reject an animation referencing an unregistered skeleton.
        self.manifest["animations"][0]["skeletonId"] = "SKL_UNKNOWN"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered skeleton", result.message)

    def test_duplicate_skeleton_ids_fail(self):
        # Duplicate skeleton identities make animation references ambiguous.
        duplicate = copy.deepcopy(self.manifest["rig"]["skeletons"][0])
        self.manifest["rig"]["skeletons"].append(duplicate)

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate skeletonId", result.message)

    def test_non_dictionary_skeleton_record_fails(self):
        # Skeleton registry entries must be objects.
        self.manifest["rig"]["skeletons"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_unknown_version_snapshot_animation_fails(self):
        # Historical snapshots must reference registered animations.
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "animationIds": ["AN_UNKNOWN"],
            },
        })

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered animation", result.message)

    def test_invalid_versions_collection_fails(self):
        # Version history must use a list when supplied.
        self.manifest["assetVersioning"]["versions"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("versions must be a list", result.message)

    def test_non_dictionary_context_fails(self):
        # Reject an invalid validation context root.
        result = self.validate([])

        self.assertEqual(result.status, "failed")

    def test_missing_manifest_context_fails(self):
        # Require a manifest in the validation context.
        result = self.validate({})

        self.assertEqual(result.status, "failed")
        self.assertIn("missing 'manifest'", result.message)

    def test_non_dictionary_manifest_fails(self):
        # Reject an invalid manifest root.
        result = self.validate({"manifest": []})

        self.assertEqual(result.status, "failed")

    def test_validation_does_not_modify_manifest(self):
        # Preserve the manifest before executing validation.
        original = copy.deepcopy(self.manifest)

        self.validate()

        # Verify that validation is read-only.
        self.assertEqual(self.manifest, original)


class TestAnimationClipTiming(unittest.TestCase):

    def setUp(self):
        # Create a rule matching Animation.json.
        self.rule = ValidationRule(
            rule_id="ANIM_CLIP_TIMING_VALID",
            category="Animation",
            validator="ValidateAnimationClipTiming",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a valid animation clip.
        self.manifest = {
            "animations": [
                {
                    "animationId": "AN_IDLE",
                    "clipName": "Idle",
                    "clip": {
                        "startFrame": 0,
                        "endFrame": 60,
                        "frameRate": 30,
                    },
                    "loop": True,
                }
            ]
        }

        self.context = {
            "manifest": self.manifest,
        }

    def validate(self, context=None):
        # Execute the clip timing handler.
        return validate_animation_clip_timing(
            None,
            self.rule,
            self.context if context is None else context,
        )

    def test_valid_clip_timing_passes(self):
        # A valid frame range and frame rate should pass.
        result = self.validate()

        self.assertEqual(result.status, "passed")
        self.assertIn("1 animation record(s)", result.message)

    def test_missing_clip_metadata_is_skipped(self):
        # Clip metadata is optional in the animation record.
        del self.manifest["animations"][0]["clip"]

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_empty_animation_registry_is_skipped(self):
        # No records means no clip metadata can be validated.
        self.manifest["animations"] = []

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_non_dictionary_clip_fails(self):
        # A supplied clip must be an object.
        self.manifest["animations"][0]["clip"] = []

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("clip must be a dictionary", result.message)

    def test_missing_start_frame_fails(self):
        # Require the beginning of the clip range.
        del self.manifest["animations"][0]["clip"]["startFrame"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("startFrame is required", result.message)

    def test_missing_end_frame_fails(self):
        # Require the end of the clip range.
        del self.manifest["animations"][0]["clip"]["endFrame"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("endFrame is required", result.message)

    def test_missing_frame_rate_fails(self):
        # Require the clip frame rate.
        del self.manifest["animations"][0]["clip"]["frameRate"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("frameRate is required", result.message)

    def test_end_frame_before_start_frame_fails(self):
        # The ending frame cannot precede the starting frame.
        self.manifest["animations"][0]["clip"]["endFrame"] = -1

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must not precede", result.message)

    def test_zero_frame_rate_fails(self):
        # A clip frame rate must be greater than zero.
        self.manifest["animations"][0]["clip"]["frameRate"] = 0

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("greater than zero", result.message)

    def test_boolean_frame_rate_fails(self):
        # Python booleans must not be accepted as numeric frame rates.
        self.manifest["animations"][0]["clip"]["frameRate"] = True

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a number", result.message)

    def test_non_integer_start_frame_fails(self):
        # Frame positions must be integers.
        self.manifest["animations"][0]["clip"]["startFrame"] = 0.5

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("startFrame must be an integer", result.message)

    def test_empty_clip_name_fails(self):
        # A supplied clip name must be non-empty.
        self.manifest["animations"][0]["clipName"] = " "

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("clipName", result.message)

    def test_non_boolean_loop_setting_fails(self):
        # A supplied loop setting must be boolean.
        self.manifest["animations"][0]["loop"] = "true"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("loop must be a boolean", result.message)


class TestAnimationRootMotion(unittest.TestCase):

    def setUp(self):
        # Create a rule matching Animation.json.
        self.rule = ValidationRule(
            rule_id="ANIM_ROOT_MOTION_VALID",
            category="Animation",
            validator="ValidateAnimationRootMotion",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a representative root-motion configuration.
        self.manifest = {
            "animations": [
                {
                    "animationId": "AN_IDLE",
                    "rootMotion": {
                        "mode": "InPlace",
                        "rootBone": "Root",
                        "extractTranslation": False,
                        "extractRotation": False,
                    },
                }
            ]
        }

        self.context = {
            "manifest": self.manifest,
        }

    def validate(self, context=None):
        # Execute the root-motion validation handler.
        return validate_animation_root_motion(
            None,
            self.rule,
            self.context if context is None else context,
        )

    def test_valid_root_motion_passes(self):
        # A valid root-motion configuration should pass.
        result = self.validate()

        self.assertEqual(result.status, "passed")
        self.assertIn("1 animation record(s)", result.message)

    def test_missing_root_motion_is_skipped(self):
        # Root-motion settings are optional.
        del self.manifest["animations"][0]["rootMotion"]

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_non_dictionary_root_motion_fails(self):
        # A supplied root-motion configuration must be an object.
        self.manifest["animations"][0]["rootMotion"] = []

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("rootMotion must be a dictionary", result.message)

    def test_missing_root_motion_mode_fails(self):
        # Root-motion settings require an explicit mode.
        del self.manifest["animations"][0]["rootMotion"]["mode"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("mode", result.message)

    def test_unsupported_root_motion_mode_fails(self):
        # Reject modes outside the supported configuration.
        self.manifest["animations"][0]["rootMotion"]["mode"] = "Unknown"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("not supported", result.message)

    def test_empty_root_bone_fails(self):
        # A supplied root bone name must be non-empty.
        self.manifest["animations"][0]["rootMotion"]["rootBone"] = ""

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("rootBone", result.message)

    def test_non_boolean_extraction_flag_fails(self):
        # Extraction settings must be boolean when supplied.
        self.manifest["animations"][0]["rootMotion"][
            "extractTranslation"
        ] = "yes"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("extractTranslation must be a boolean", result.message)


class TestAnimationValidationHandlerRegistration(unittest.TestCase):

    def test_registers_all_animation_handlers(self):
        # Register the animation handlers through the service.
        service = FakeValidationService()

        register_animation_validation_handlers(service)

        self.assertEqual(
            sorted(service.handlers.keys()),
            [
                "ValidateAnimationClipTiming",
                "ValidateAnimationManifestConsistency",
                "ValidateAnimationRootMotion",
            ],
        )

        self.assertIs(
            service.handlers["ValidateAnimationManifestConsistency"],
            validate_animation_manifest_consistency,
        )

        self.assertIs(
            service.handlers["ValidateAnimationClipTiming"],
            validate_animation_clip_timing,
        )

        self.assertIs(
            service.handlers["ValidateAnimationRootMotion"],
            validate_animation_root_motion,
        )

    def test_rejects_none_service(self):
        # Reject a missing service integration point.
        with self.assertRaises(TypeError):
            register_animation_validation_handlers(None)

    def test_rejects_service_without_register_handler(self):
        # Require the service registration interface.
        with self.assertRaises(TypeError):
            register_animation_validation_handlers(object())

    def test_propagates_duplicate_handler_registration(self):
        # Preserve the service's duplicate-registration behavior.
        service = FakeValidationService()

        register_animation_validation_handlers(service)

        with self.assertRaises(ValueError):
            register_animation_validation_handlers(service)


if __name__ == "__main__":
    unittest.main()
