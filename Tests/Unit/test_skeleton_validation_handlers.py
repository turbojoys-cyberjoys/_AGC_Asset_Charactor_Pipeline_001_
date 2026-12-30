
import copy
import unittest

from Pipeline.Validation.SkeletonValidationHandlers import (
    register_skeleton_validation_handlers,
    validate_skeleton_manifest_consistency,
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


class TestSkeletonValidationHandlers(unittest.TestCase):

    def setUp(self):
        # Create a rule matching the Skeleton.json configuration.
        self.rule = ValidationRule(
            rule_id="SKL_MANIFEST_CONSISTENT",
            category="Skeleton",
            validator="ValidateSkeletonManifestConsistency",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a representative skeleton manifest.
        self.manifest = {
            "files": [
                {
                    "fileId": "FILE_SKEL_001",
                    "role": "SkeletonSource",
                    "path": "04_Rigging/Humanoid.fbx",
                    "format": "FBX",
                }
            ],
            "rig": {
                "skeletons": [
                    {
                        "skeletonId": "SKL_HUMANOID",
                        "skeletonName": "Humanoid",
                        "skeletonType": "Humanoid",
                        "sourceFileId": "FILE_SKEL_001",
                        "profileId": "Humanoid_2",
                        "profileVersion": "1.0",
                        "rootBone": "Root",
                    }
                ],
                "meshBindings": [],
            },
            "animations": [],
            "assetVersioning": {
                "versions": [],
            },
        }

        # Supply the manifest through the established validation context.
        self.context = {
            "manifest": self.manifest,
        }

    def validate(self, context=None):
        # Execute the configured skeleton validation handler.
        return validate_skeleton_manifest_consistency(
            None,
            self.rule,
            self.context if context is None else context,
        )

    def test_valid_skeleton_manifest_passes(self):
        # Validate a complete skeleton record and source file reference.
        result = self.validate()

        self.assertEqual(result.status, "passed")
        self.assertIn("1 skeleton record(s)", result.message)

    def test_empty_skeleton_registry_is_skipped(self):
        # An empty registry without references has nothing to validate.
        self.manifest["rig"]["skeletons"] = []
        self.manifest["files"] = []

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_missing_rig_section_is_skipped(self):
        # Characters may be validated before entering the rigging stage.
        manifest = {
            "files": [],
        }

        result = self.validate({"manifest": manifest})

        self.assertEqual(result.status, "skipped")

    def test_non_dictionary_rig_section_fails(self):
        # Reject a malformed rig section.
        self.manifest["rig"] = []

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("rig must be a dictionary", result.message)

    def test_missing_skeleton_registry_fails(self):
        # Require the skeleton registry when a rig section exists.
        self.manifest["rig"].pop("skeletons")

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("rig.skeletons must be a list", result.message)

    def test_non_list_skeleton_registry_fails(self):
        # Reject an invalid skeleton registry container.
        self.manifest["rig"]["skeletons"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")

    def test_non_dictionary_skeleton_record_fails(self):
        # Every skeleton registry entry must be an object.
        self.manifest["rig"]["skeletons"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_missing_skeleton_id_fails(self):
        # Require a stable skeleton identifier.
        del self.manifest["rig"]["skeletons"][0]["skeletonId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("skeletonId", result.message)

    def test_empty_skeleton_id_fails(self):
        # Reject an empty skeleton identifier.
        self.manifest["rig"]["skeletons"][0]["skeletonId"] = " "

        result = self.validate()

        self.assertEqual(result.status, "failed")

    def test_missing_skeleton_name_fails(self):
        # Require a descriptive skeleton name.
        del self.manifest["rig"]["skeletons"][0]["skeletonName"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("skeletonName", result.message)

    def test_missing_skeleton_type_fails(self):
        # Require a skeleton type.
        del self.manifest["rig"]["skeletons"][0]["skeletonType"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("skeletonType", result.message)

    def test_missing_source_file_id_fails(self):
        # Require a central source file reference.
        del self.manifest["rig"]["skeletons"][0]["sourceFileId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("sourceFileId", result.message)

    def test_duplicate_skeleton_ids_fail(self):
        # Duplicate skeleton IDs make registry references ambiguous.
        duplicate = copy.deepcopy(
            self.manifest["rig"]["skeletons"][0]
        )
        self.manifest["rig"]["skeletons"].append(duplicate)

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate skeletonId", result.message)

    def test_missing_file_registry_fails_when_skeletons_exist(self):
        # Skeleton source references require the central file registry.
        del self.manifest["files"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("files must be a list", result.message)

    def test_non_list_file_registry_fails(self):
        # Reject a malformed central file registry.
        self.manifest["files"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")

    def test_non_dictionary_file_record_fails(self):
        # File registry entries must be objects.
        self.manifest["files"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_missing_file_id_fails(self):
        # Every file record needs a stable identifier.
        del self.manifest["files"][0]["fileId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("fileId", result.message)

    def test_duplicate_file_ids_fail(self):
        # Duplicate file IDs make source resolution ambiguous.
        duplicate = copy.deepcopy(self.manifest["files"][0])
        self.manifest["files"].append(duplicate)

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate fileId", result.message)

    def test_unknown_skeleton_source_file_fails(self):
        # Reject a skeleton referencing an unregistered source file.
        self.manifest["rig"]["skeletons"][0]["sourceFileId"] = (
            "FILE_UNKNOWN"
        )

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unknown source file ID", result.message)

    def test_non_list_mesh_bindings_fail(self):
        # Validate the current rig mesh binding collection.
        self.manifest["rig"]["meshBindings"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("meshBindings must be a list", result.message)

    def test_unknown_mesh_binding_skeleton_fails(self):
        # Reject a mesh binding that references an unknown skeleton.
        self.manifest["rig"]["meshBindings"].append({
            "meshId": "MSH_BODY",
            "skeletonId": "SKL_UNKNOWN",
        })

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered skeleton", result.message)

    def test_non_list_animations_fail(self):
        # Validate the animation collection before inspecting references.
        self.manifest["animations"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("animations must be a list", result.message)

    def test_unknown_animation_skeleton_fails(self):
        # Reject animations that reference unknown skeletons.
        self.manifest["animations"].append({
            "animationId": "AN_IDLE",
            "skeletonId": "SKL_UNKNOWN",
        })

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered skeleton", result.message)

    def test_non_dictionary_asset_versioning_fails(self):
        # Reject malformed versioning containers.
        self.manifest["assetVersioning"] = []

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("assetVersioning must be a dictionary", result.message)

    def test_unknown_version_snapshot_skeleton_fails(self):
        # Historical snapshots must reference registered skeletons.
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "skeletonIds": ["SKL_UNKNOWN"],
            },
        })

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered skeleton", result.message)

    def test_non_list_snapshot_skeleton_ids_fail(self):
        # Snapshot skeleton references must be stored as a list.
        self.manifest["assetVersioning"]["versions"].append({
            "versionId": "VER_001",
            "snapshot": {
                "skeletonIds": {},
            },
        })

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("skeletonIds must be a list", result.message)

    def test_missing_manifest_context_fails(self):
        # Require a manifest in the validation context.
        result = self.validate({})

        self.assertEqual(result.status, "failed")
        self.assertIn("missing 'manifest'", result.message)

    def test_non_dictionary_context_fails(self):
        # Reject an invalid validation context root.
        result = self.validate([])

        self.assertEqual(result.status, "failed")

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


class TestSkeletonValidationHandlerRegistration(unittest.TestCase):

    def test_registers_skeleton_handler(self):
        # Register the handler through the service integration point.
        service = FakeValidationService()

        register_skeleton_validation_handlers(service)

        self.assertIn(
            "ValidateSkeletonManifestConsistency",
            service.handlers,
        )

        self.assertIs(
            service.handlers["ValidateSkeletonManifestConsistency"],
            validate_skeleton_manifest_consistency,
        )

    def test_rejects_none_service(self):
        # Reject a missing service integration point.
        with self.assertRaises(TypeError):
            register_skeleton_validation_handlers(None)

    def test_rejects_service_without_register_handler(self):
        # Require the service registration interface.
        with self.assertRaises(TypeError):
            register_skeleton_validation_handlers(object())

    def test_propagates_duplicate_handler_registration(self):
        # Preserve the service's duplicate-registration behavior.
        service = FakeValidationService()

        register_skeleton_validation_handlers(service)

        with self.assertRaises(ValueError):
            register_skeleton_validation_handlers(service)


if __name__ == "__main__":
    unittest.main()
