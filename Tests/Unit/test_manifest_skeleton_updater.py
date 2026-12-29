
import copy
import unittest

from ManifestSkeletonUpdater import update_manifest_skeleton


class TestManifestSkeletonUpdater(unittest.TestCase):

    def setUp(self):
        # Create a manifest containing one registered skeleton.
        self.manifest = {
            "rig": {
                "skeletons": [
                    {
                        "skeletonId": "SKL_001",
                        "skeletonName": "SKL_Humanoid",
                        "skeletonType": "Humanoid",
                        "sourceFileId": "SRC_001",
                        "profileId": "Humanoid_2",
                        "profileVersion": "1.0",
                        "rootBone": "Root",
                        "validationStatus": "NotValidated"
                    }
                ]
            }
        }

    def test_update_skeleton_name(self):
        # Verify that the skeleton name can be updated.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {"skeletonName": "SKL_Humanoid_Updated"}
        )

        self.assertEqual(
            result["skeletonName"],
            "SKL_Humanoid_Updated"
        )

    def test_update_skeleton_type(self):
        # Verify that the skeleton type can be updated.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {"skeletonType": "Creature"}
        )

        self.assertEqual(result["skeletonType"], "Creature")

    def test_update_source_file_id(self):
        # Verify that the source file reference can be updated.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {"sourceFileId": "SRC_002"}
        )

        self.assertEqual(result["sourceFileId"], "SRC_002")

    def test_update_multiple_fields(self):
        # Verify that multiple fields can be updated together.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {
                "skeletonName": "SKL_Creature",
                "skeletonType": "Creature",
                "sourceFileId": "SRC_002",
                "rootBone": "CreatureRoot"
            }
        )

        self.assertEqual(result["skeletonName"], "SKL_Creature")
        self.assertEqual(result["skeletonType"], "Creature")
        self.assertEqual(result["sourceFileId"], "SRC_002")
        self.assertEqual(result["rootBone"], "CreatureRoot")

    def test_preserves_unmodified_fields(self):
        # Verify that fields not included in the update remain unchanged.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {"rootBone": "NewRoot"}
        )

        self.assertEqual(result["profileId"], "Humanoid_2")
        self.assertEqual(result["profileVersion"], "1.0")
        self.assertEqual(
            result["validationStatus"],
            "NotValidated"
        )

    def test_add_optional_metadata(self):
        # Verify that additional optional metadata can be added.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {
                "definitionPath": "Shared/Skeletons/Humanoid_2.json"
            }
        )

        self.assertEqual(
            result["definitionPath"],
            "Shared/Skeletons/Humanoid_2.json"
        )

    def test_update_nested_metadata(self):
        # Verify that nested optional metadata can be updated.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {
                "bindPose": {
                    "poseName": "A_Pose",
                    "isReferencePose": True
                }
            }
        )

        self.assertEqual(
            result["bindPose"]["poseName"],
            "A_Pose"
        )

    def test_returns_deep_copy(self):
        # Verify that modifying returned nested data cannot affect the manifest.
        result = update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            {
                "bindPose": {
                    "poseName": "A_Pose",
                    "tags": ["reference"]
                }
            }
        )

        result["bindPose"]["tags"].append("modified")

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["bindPose"]["tags"],
            ["reference"]
        )

    def test_does_not_modify_update_payload(self):
        # Verify that nested update data is not retained by reference.
        updates = {
            "bindPose": {
                "poseName": "A_Pose",
                "tags": ["reference"]
            }
        }

        update_manifest_skeleton(
            self.manifest,
            "SKL_001",
            updates
        )

        updates["bindPose"]["tags"].append("modified")

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["bindPose"]["tags"],
            ["reference"]
        )

    def test_rejects_empty_skeleton_id(self):
        # Verify that an empty skeleton ID is rejected.
        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                "",
                {"skeletonName": "Updated"}
            )

    def test_rejects_non_string_skeleton_id(self):
        # Verify that a non-string skeleton ID is rejected.
        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                123,
                {"skeletonName": "Updated"}
            )

    def test_rejects_non_dictionary_updates(self):
        # Verify that update payloads must be dictionaries.
        with self.assertRaises(TypeError):
            update_manifest_skeleton(
                self.manifest,
                "SKL_001",
                []
            )

    def test_rejects_skeleton_id_update(self):
        # Verify that the skeleton identity cannot be changed.
        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                "SKL_001",
                {"skeletonId": "SKL_002"}
            )

    def test_rejects_unknown_skeleton(self):
        # Verify that updating an unregistered skeleton is rejected.
        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                "SKL_UNKNOWN",
                {"skeletonName": "Updated"}
            )

    def test_rejects_empty_skeleton_name(self):
        # Verify that an invalid merged skeleton name is rejected.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                "SKL_001",
                {"skeletonName": ""}
            )

        self.assertEqual(self.manifest, original)

    def test_rejects_invalid_skeleton_type(self):
        # Verify that an invalid merged skeleton type is rejected.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                "SKL_001",
                {"skeletonType": ""}
            )

        self.assertEqual(self.manifest, original)

    def test_rejects_empty_source_file_id(self):
        # Verify that an invalid merged source reference is rejected.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_skeleton(
                self.manifest,
                "SKL_001",
                {"sourceFileId": ""}
            )

        self.assertEqual(self.manifest, original)


if __name__ == "__main__":
    unittest.main()
