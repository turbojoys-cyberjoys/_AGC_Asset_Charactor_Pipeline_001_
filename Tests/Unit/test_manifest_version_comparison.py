
import unittest

from ManifestVersionComparison import compare_manifest_versions


class TestManifestVersionComparison(unittest.TestCase):

    def setUp(self):
        # Build two snapshots with a mixture of added, removed,
        # and unchanged logical asset IDs.
        self.manifest = {
            "assetVersioning": {
                "currentVersionId": "VER_002",
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "fileIds": ["FILE_001", "FILE_002"],
                            "meshIds": ["MSH_001"],
                            "skeletonIds": ["SKL_001"],
                            "animationIds": ["AN_001"],
                            "materialIds": ["MAT_001"],
                            "textureIds": ["TEX_001"],
                        },
                    },
                    {
                        "versionId": "VER_002",
                        "snapshot": {
                            "fileIds": ["FILE_002", "FILE_003"],
                            "meshIds": ["MSH_001", "MSH_002"],
                            "skeletonIds": ["SKL_001"],
                            "animationIds": ["AN_002"],
                            "materialIds": ["MAT_001", "MAT_002"],
                            "textureIds": ["TEX_002"],
                        },
                    },
                ],
            }
        }

    def test_compare_versions_reports_added_and_removed_ids(self):
        # Compare the older version against the newer version.
        result = compare_manifest_versions(
            self.manifest,
            "VER_001",
            "VER_002",
        )

        self.assertEqual(
            result["categories"]["files"]["added"],
            ["FILE_003"],
        )
        self.assertEqual(
            result["categories"]["files"]["removed"],
            ["FILE_001"],
        )

    def test_compare_versions_checks_all_categories(self):
        # Verify the expected changes for every snapshot category.
        result = compare_manifest_versions(
            self.manifest,
            "VER_001",
            "VER_002",
        )

        expected = {
            "files": {
                "added": ["FILE_003"],
                "removed": ["FILE_001"],
            },
            "meshes": {
                "added": ["MSH_002"],
                "removed": [],
            },
            "skeletons": {
                "added": [],
                "removed": [],
            },
            "animations": {
                "added": ["AN_002"],
                "removed": ["AN_001"],
            },
            "materials": {
                "added": ["MAT_002"],
                "removed": [],
            },
            "textures": {
                "added": ["TEX_002"],
                "removed": ["TEX_001"],
            },
        }

        self.assertEqual(result["categories"], expected)

    def test_compare_versions_returns_version_identifiers(self):
        # Preserve the identifiers used for the comparison.
        result = compare_manifest_versions(
            self.manifest,
            "VER_001",
            "VER_002",
        )

        self.assertEqual(result["versionAId"], "VER_001")
        self.assertEqual(result["versionBId"], "VER_002")

    def test_compare_versions_reverse_direction(self):
        # Reverse the comparison and ensure added/removed are reversed.
        result = compare_manifest_versions(
            self.manifest,
            "VER_002",
            "VER_001",
        )

        self.assertEqual(
            result["categories"]["files"]["added"],
            ["FILE_001"],
        )
        self.assertEqual(
            result["categories"]["files"]["removed"],
            ["FILE_003"],
        )

    def test_compare_identical_version_returns_no_changes(self):
        # Comparing a version with itself should produce empty changes.
        result = compare_manifest_versions(
            self.manifest,
            "VER_001",
            "VER_001",
        )

        for changes in result["categories"].values():
            self.assertEqual(changes["added"], [])
            self.assertEqual(changes["removed"], [])

    def test_unchanged_ids_are_not_reported(self):
        # FILE_002 and MSH_001 exist in both snapshots.
        result = compare_manifest_versions(
            self.manifest,
            "VER_001",
            "VER_002",
        )

        self.assertNotIn(
            "FILE_002",
            result["categories"]["files"]["added"],
        )
        self.assertNotIn(
            "FILE_002",
            result["categories"]["files"]["removed"],
        )
        self.assertNotIn(
            "MSH_001",
            result["categories"]["meshes"]["added"],
        )
        self.assertNotIn(
            "MSH_001",
            result["categories"]["meshes"]["removed"],
        )

    def test_compare_does_not_modify_manifest(self):
        # Keep a copy to verify that comparison is read-only.
        import copy
        original = copy.deepcopy(self.manifest)

        compare_manifest_versions(
            self.manifest,
            "VER_001",
            "VER_002",
        )

        self.assertEqual(self.manifest, original)

    def test_invalid_manifest_root_raises_type_error(self):
        # Reject a manifest that is not a dictionary.
        with self.assertRaises(TypeError):
            compare_manifest_versions(
                [],
                "VER_001",
                "VER_002",
            )

    def test_missing_version_raises_value_error(self):
        # Reject a version identifier that does not exist.
        with self.assertRaises(ValueError):
            compare_manifest_versions(
                self.manifest,
                "VER_001",
                "VER_MISSING",
            )

    def test_empty_version_a_id_raises_value_error(self):
        # Require a usable first version identifier.
        with self.assertRaises(ValueError):
            compare_manifest_versions(
                self.manifest,
                "",
                "VER_002",
            )

    def test_empty_version_b_id_raises_value_error(self):
        # Require a usable second version identifier.
        with self.assertRaises(ValueError):
            compare_manifest_versions(
                self.manifest,
                "VER_001",
                "",
            )

    def test_missing_snapshot_field_raises_value_error(self):
        # Reject incomplete snapshot data instead of assuming no assets.
        broken_manifest = {
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "fileIds": [],
                        },
                    },
                    {
                        "versionId": "VER_002",
                        "snapshot": {
                            "fileIds": [],
                        },
                    },
                ],
            }
        }

        with self.assertRaises(ValueError):
            compare_manifest_versions(
                broken_manifest,
                "VER_001",
                "VER_002",
            )

    def test_duplicate_snapshot_ids_raise_value_error(self):
        # Reject duplicate IDs in a snapshot.
        broken_manifest = {
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "fileIds": ["FILE_001", "FILE_001"],
                        },
                    },
                    {
                        "versionId": "VER_002",
                        "snapshot": {
                            "fileIds": [],
                        },
                    },
                ],
            }
        }

        with self.assertRaises(ValueError):
            compare_manifest_versions(
                broken_manifest,
                "VER_001",
                "VER_002",
            )


if __name__ == "__main__":
    unittest.main()
