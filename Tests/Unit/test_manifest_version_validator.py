
import unittest

from ManifestVersionValidator import validate_manifest_versions
from ManifestLoader import validate_manifest_report


def make_version(version_id="VER_001", parent_id=None):
    return {
        "versionId": version_id,
        "parentVersionId": parent_id,
        "createdAt": "2026-12-25T09:00:00Z",
        "changeType": "Initial",
        "description": "Test version.",
        "snapshot": {
            "fileIds": ["SRC_001"],
            "meshIds": ["MSH_Warrior_Body"],
            "skeletonIds": ["SKL_Humanoid_2"],
            "animationIds": [],
            "materialIds": [],
            "textureIds": [],
        },
    }


def make_versioning(versions=None, current_id="VER_001"):
    if versions is None:
        versions = [make_version()]

    return {
        "currentVersionId": current_id,
        "versions": versions,
    }


class TestManifestVersionValidator(unittest.TestCase):

    def test_empty_versioning_is_accepted(self):
        errors = validate_manifest_versions({
            "assetVersioning": {},
        })

        self.assertEqual(errors, [])

    def test_valid_single_version(self):
        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(),
        })

        self.assertEqual(errors, [])

    def test_valid_parent_relationship(self):
        versions = [
            make_version("VER_001"),
            make_version("VER_002", "VER_001"),
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(
                versions,
                "VER_002",
            ),
        })

        self.assertEqual(errors, [])

    def test_unknown_current_version_is_reported(self):
        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(
                current_id="VER_UNKNOWN",
            ),
        })

        self.assertTrue(
            any("does not reference an existing version" in error
                for error in errors)
        )

    def test_duplicate_version_ids_are_reported(self):
        versions = [
            make_version("VER_001"),
            make_version("VER_001"),
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(versions),
        })

        self.assertTrue(
            any("Duplicate versionId" in error for error in errors)
        )

    def test_unknown_parent_version_is_reported(self):
        versions = [
            make_version("VER_001", "VER_UNKNOWN"),
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(versions),
        })

        self.assertTrue(
            any("unknown parent" in error for error in errors)
        )

    def test_parent_cycle_is_reported(self):
        versions = [
            make_version("VER_001", "VER_002"),
            make_version("VER_002", "VER_001"),
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(versions),
        })

        self.assertTrue(
            any("contains a cycle" in error for error in errors)
        )

    def test_invalid_timestamp_is_reported(self):
        version = make_version()
        version["createdAt"] = "not-a-date"

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning([version]),
        })

        self.assertTrue(
            any("valid ISO 8601 timestamp" in error for error in errors)
        )

    def test_duplicate_snapshot_ids_are_reported(self):
        version = make_version()
        version["snapshot"]["fileIds"] = [
            "SRC_001",
            "SRC_001",
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning([version]),
        })

        self.assertTrue(
            any("contains duplicate ID" in error for error in errors)
        )

    def test_loader_report_includes_versioning_category(self):
        manifest = {
            "assetVersioning": make_versioning(
                current_id="VER_UNKNOWN",
            ),
        }

        report = validate_manifest_report(manifest)

        versioning_issues = [
            issue
            for issue in report.issues
            if issue.category == "versioning"
        ]

        self.assertTrue(versioning_issues)
        self.assertFalse(report.is_valid)

    def test_list_parent_id_is_reported_without_crashing(self):
        versions = [
            make_version("VER_001", ["VER_002"]),
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(versions),
        })

        self.assertTrue(
            any(
                "parentVersionId must be a non-empty string or null"
                in error
                for error in errors
            )
        )

    def test_dictionary_parent_id_is_reported_without_crashing(self):
        versions = [
            make_version("VER_001", {"id": "VER_002"}),
        ]

        errors = validate_manifest_versions({
            "assetVersioning": make_versioning(versions),
        })

        self.assertTrue(
            any(
                "parentVersionId must be a non-empty string or null"
                in error
                for error in errors
            )
        )


if __name__ == "__main__":
    unittest.main()
