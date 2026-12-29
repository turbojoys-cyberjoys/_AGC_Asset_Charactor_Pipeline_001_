
import unittest

from ManifestSkeletonManager import (
    register_manifest_skeleton,
    get_manifest_skeleton,
    list_manifest_skeletons,
)


class TestManifestSkeletonManager(unittest.TestCase):

    def setUp(self):
        # Create a manifest with an empty skeleton registry.
        self.manifest = {
            "rig": {
                "skeletons": []
            }
        }

        # Create a valid skeleton record for registry operations.
        self.skeleton_record = {
            "skeletonId": "SKL_001",
            "skeletonName": "SKL_Humanoid",
            "skeletonType": "Humanoid",
            "sourceFileId": "SRC_001",
            "profileId": "Humanoid_2",
            "profileVersion": "1.0",
            "rootBone": "Root",
            "validationStatus": "NotValidated"
        }

    def test_register_skeleton(self):
        # Verify that a valid skeleton can be registered.
        result = register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        self.assertEqual(result["skeletonId"], "SKL_001")
        self.assertEqual(len(self.manifest["rig"]["skeletons"]), 1)

    def test_register_preserves_all_fields(self):
        # Verify that optional metadata is preserved during registration.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0],
            self.skeleton_record
        )

    def test_register_returns_deep_copy(self):
        # Verify that modifying the returned record cannot affect the manifest.
        result = register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        result["rootBone"] = "ModifiedRoot"

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["rootBone"],
            "Root"
        )

    def test_register_does_not_retain_input_reference(self):
        # Verify that modifying the input record cannot affect the registry.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        self.skeleton_record["rootBone"] = "ModifiedRoot"

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["rootBone"],
            "Root"
        )

    def test_register_multiple_skeletons(self):
        # Verify that multiple skeletons can be registered.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        second_skeleton = dict(self.skeleton_record)
        second_skeleton["skeletonId"] = "SKL_002"
        second_skeleton["skeletonName"] = "SKL_Creature"
        second_skeleton["skeletonType"] = "Creature"

        register_manifest_skeleton(
            self.manifest,
            second_skeleton
        )

        self.assertEqual(len(self.manifest["rig"]["skeletons"]), 2)

    def test_rejects_duplicate_skeleton_id(self):
        # Verify that duplicate skeleton IDs cannot be registered.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        with self.assertRaises(ValueError):
            register_manifest_skeleton(
                self.manifest,
                self.skeleton_record
            )

    def test_rejects_non_dictionary_record(self):
        # Verify that skeleton records must be dictionaries.
        with self.assertRaises(TypeError):
            register_manifest_skeleton(
                self.manifest,
                []
            )

    def test_rejects_missing_skeleton_id(self):
        # Verify that skeletonId is required.
        record = dict(self.skeleton_record)
        del record["skeletonId"]

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_empty_skeleton_id(self):
        # Verify that skeletonId cannot be empty.
        record = dict(self.skeleton_record)
        record["skeletonId"] = ""

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_non_string_skeleton_id(self):
        # Verify that skeletonId must be a string.
        record = dict(self.skeleton_record)
        record["skeletonId"] = 123

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_missing_skeleton_name(self):
        # Verify that skeletonName is required.
        record = dict(self.skeleton_record)
        del record["skeletonName"]

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_empty_skeleton_name(self):
        # Verify that skeletonName cannot be empty.
        record = dict(self.skeleton_record)
        record["skeletonName"] = ""

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_missing_skeleton_type(self):
        # Verify that skeletonType is required.
        record = dict(self.skeleton_record)
        del record["skeletonType"]

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_empty_skeleton_type(self):
        # Verify that skeletonType cannot be empty.
        record = dict(self.skeleton_record)
        record["skeletonType"] = ""

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_missing_source_file_id(self):
        # Verify that sourceFileId is required.
        record = dict(self.skeleton_record)
        del record["sourceFileId"]

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_rejects_empty_source_file_id(self):
        # Verify that sourceFileId cannot be empty.
        record = dict(self.skeleton_record)
        record["sourceFileId"] = ""

        with self.assertRaises(ValueError):
            register_manifest_skeleton(self.manifest, record)

    def test_get_existing_skeleton(self):
        # Verify that a registered skeleton can be retrieved.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        result = get_manifest_skeleton(
            self.manifest,
            "SKL_001"
        )

        self.assertEqual(result["skeletonId"], "SKL_001")

    def test_get_returns_deep_copy(self):
        # Verify that retrieved data is independent of the manifest.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        result = get_manifest_skeleton(
            self.manifest,
            "SKL_001"
        )

        result["rootBone"] = "ModifiedRoot"

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["rootBone"],
            "Root"
        )

    def test_get_unknown_skeleton(self):
        # Verify that an unknown skeleton returns None.
        result = get_manifest_skeleton(
            self.manifest,
            "SKL_UNKNOWN"
        )

        self.assertIsNone(result)

    def test_get_rejects_empty_skeleton_id(self):
        # Verify that an empty lookup ID is rejected.
        with self.assertRaises(ValueError):
            get_manifest_skeleton(self.manifest, "")

    def test_get_rejects_non_string_skeleton_id(self):
        # Verify that a non-string lookup ID is rejected.
        with self.assertRaises(ValueError):
            get_manifest_skeleton(self.manifest, 123)

    def test_list_skeletons(self):
        # Verify that all registered skeletons can be listed.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        result = list_manifest_skeletons(self.manifest)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["skeletonId"], "SKL_001")

    def test_list_returns_deep_copies(self):
        # Verify that modifying listed records cannot affect the manifest.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        result = list_manifest_skeletons(self.manifest)
        result[0]["rootBone"] = "ModifiedRoot"

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["rootBone"],
            "Root"
        )

    def test_list_filters_by_skeleton_type(self):
        # Verify that skeleton type filtering returns matching records.
        register_manifest_skeleton(
            self.manifest,
            self.skeleton_record
        )

        second_skeleton = dict(self.skeleton_record)
        second_skeleton["skeletonId"] = "SKL_002"
        second_skeleton["skeletonName"] = "SKL_Creature"
        second_skeleton["skeletonType"] = "Creature"

        register_manifest_skeleton(
            self.manifest,
            second_skeleton
        )

        result = list_manifest_skeletons(
            self.manifest,
            skeleton_type="Creature"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["skeletonId"], "SKL_002")

    def test_list_returns_empty_for_unmatched_type(self):
        # Verify that an unmatched type produces an empty list.
        result = list_manifest_skeletons(
            self.manifest,
            skeleton_type="Quadruped"
        )

        self.assertEqual(result, [])

    def test_list_rejects_invalid_skeleton_type(self):
        # Verify that an invalid filter value is rejected.
        with self.assertRaises(ValueError):
            list_manifest_skeletons(
                self.manifest,
                skeleton_type=""
            )


if __name__ == "__main__":
    unittest.main()
