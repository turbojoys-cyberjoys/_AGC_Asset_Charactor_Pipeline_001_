
import copy
import unittest

from ManifestExportManager import (
    register_manifest_export,
    get_manifest_export,
    list_manifest_exports,
)
from ManifestExportQuery import find_manifest_exports
from ManifestExportFileReferenceQuery import (
    find_manifest_export_file_references,
)
from ManifestExportValidator import validate_manifest_exports


def make_manifest():
    return {
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {
                    "versionId": "VER_001",
                    "parentVersionId": None,
                },
                {
                    "versionId": "VER_002",
                    "parentVersionId": "VER_001",
                },
            ],
        },
        "exports": [],
    }


def make_export(
    export_id="EXP_001",
    engine="Unity",
    version_id="VER_001",
    status="Success",
    files=None,
):
    if files is None:
        files = [
            {
                "fileId": "FILE_EXPORT_001",
                "path": "07_Engine/Unity/CHR_Warrior_001.fbx",
            }
        ]

    return {
        "exportId": export_id,
        "engine": engine,
        "exportProfile": "Unity_Generic",
        "versionId": version_id,
        "status": status,
        "files": files,
    }


class TestManifestExportManager(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.export = make_export()

    def test_register_export(self):
        result = register_manifest_export(
            self.manifest,
            self.export
        )

        self.assertEqual(result["exportId"], "EXP_001")
        self.assertEqual(len(self.manifest["exports"]), 1)

    def test_register_export_returns_copy(self):
        result = register_manifest_export(
            self.manifest,
            self.export
        )

        result["status"] = "Modified"

        self.assertEqual(
            self.manifest["exports"][0]["status"],
            "Success"
        )

    def test_register_export_stores_copy_of_input(self):
        register_manifest_export(
            self.manifest,
            self.export
        )

        self.export["status"] = "Modified"

        self.assertEqual(
            self.manifest["exports"][0]["status"],
            "Success"
        )

    def test_register_duplicate_export_id_fails(self):
        register_manifest_export(self.manifest, self.export)

        with self.assertRaises(ValueError):
            register_manifest_export(
                self.manifest,
                copy.deepcopy(self.export)
            )

    def test_register_unknown_version_fails(self):
        export = make_export(version_id="VER_UNKNOWN")

        with self.assertRaises(ValueError):
            register_manifest_export(self.manifest, export)

        self.assertEqual(self.manifest["exports"], [])

    def test_register_missing_required_field_fails(self):
        export = make_export()
        del export["exportProfile"]

        with self.assertRaises(ValueError):
            register_manifest_export(self.manifest, export)

    def test_register_invalid_file_record_fails(self):
        export = make_export(files=[{"fileId": "FILE_001"}])

        with self.assertRaises(ValueError):
            register_manifest_export(self.manifest, export)

    def test_register_duplicate_file_id_fails(self):
        export = make_export(files=[
            {
                "fileId": "FILE_001",
                "path": "output/a.fbx",
            },
            {
                "fileId": "FILE_001",
                "path": "output/b.fbx",
            },
        ])

        with self.assertRaises(ValueError):
            register_manifest_export(self.manifest, export)

    def test_get_export_returns_copy(self):
        register_manifest_export(self.manifest, self.export)

        result = get_manifest_export(self.manifest, "EXP_001")
        result["status"] = "Modified"

        self.assertEqual(
            self.manifest["exports"][0]["status"],
            "Success"
        )

    def test_get_missing_export_returns_none(self):
        self.assertIsNone(
            get_manifest_export(self.manifest, "EXP_UNKNOWN")
        )

    def test_list_exports_returns_copies(self):
        register_manifest_export(self.manifest, self.export)

        results = list_manifest_exports(self.manifest)
        results[0]["status"] = "Modified"

        self.assertEqual(
            self.manifest["exports"][0]["status"],
            "Success"
        )

    def test_list_exports_filters_by_engine(self):
        register_manifest_export(self.manifest, self.export)
        register_manifest_export(
            self.manifest,
            make_export(
                export_id="EXP_002",
                engine="Unreal"
            )
        )

        results = list_manifest_exports(
            self.manifest,
            engine="Unity"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["engine"], "Unity")

    def test_invalid_manifest_root_fails(self):
        with self.assertRaises(TypeError):
            list_manifest_exports([],)

    def test_invalid_export_collection_fails(self):
        with self.assertRaises(ValueError):
            list_manifest_exports({"exports": {}})

    def test_invalid_export_id_query_fails(self):
        with self.assertRaises(ValueError):
            get_manifest_export(self.manifest, "")


class TestManifestExportQuery(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()

        self.manifest["exports"] = [
            make_export(
                export_id="EXP_001",
                engine="Unity",
                version_id="VER_001",
                status="Success",
            ),
            make_export(
                export_id="EXP_002",
                engine="Unreal",
                version_id="VER_001",
                status="Success",
            ),
            make_export(
                export_id="EXP_003",
                engine="Unity",
                version_id="VER_002",
                status="Failed",
                files=[],
            ),
        ]

    def test_find_all_exports(self):
        results = find_manifest_exports(self.manifest)

        self.assertEqual(len(results), 3)

    def test_filter_by_engine(self):
        results = find_manifest_exports(
            self.manifest,
            engine="Unity"
        )

        self.assertEqual(len(results), 2)

    def test_filter_by_status(self):
        results = find_manifest_exports(
            self.manifest,
            status="Failed"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["exportId"], "EXP_003")

    def test_filter_by_version(self):
        results = find_manifest_exports(
            self.manifest,
            version_id="VER_002"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["exportId"], "EXP_003")

    def test_combine_filters(self):
        results = find_manifest_exports(
            self.manifest,
            engine="Unity",
            status="Success",
            version_id="VER_001"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["exportId"], "EXP_001")

    def test_no_match_returns_empty_list(self):
        results = find_manifest_exports(
            self.manifest,
            engine="Godot"
        )

        self.assertEqual(results, [])

    def test_query_returns_copies(self):
        results = find_manifest_exports(self.manifest)
        results[0]["status"] = "Modified"

        self.assertEqual(
            self.manifest["exports"][0]["status"],
            "Success"
        )

    def test_invalid_filter_fails(self):
        with self.assertRaises(ValueError):
            find_manifest_exports(
                self.manifest,
                engine=""
            )


class TestManifestExportFileReferenceQuery(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()

        self.manifest["exports"] = [
            make_export(
                export_id="EXP_001",
                files=[
                    {
                        "fileId": "FILE_SHARED",
                        "path": "07_Engine/Unity/a.fbx",
                    },
                    {
                        "fileId": "FILE_OTHER",
                        "path": "07_Engine/Unity/a.png",
                    },
                ]
            ),
            make_export(
                export_id="EXP_002",
                engine="Unreal",
                files=[
                    {
                        "fileId": "FILE_SHARED",
                        "path": "07_Engine/Unreal/a.fbx",
                    },
                ]
            ),
        ]

    def test_find_references_across_exports(self):
        results = find_manifest_export_file_references(
            self.manifest,
            "FILE_SHARED"
        )

        self.assertEqual(len(results), 2)

    def test_reference_contains_export_record_id(self):
        results = find_manifest_export_file_references(
            self.manifest,
            "FILE_SHARED"
        )

        self.assertEqual(
            results[0]["recordId"],
            "EXP_001"
        )

    def test_reference_contains_field_location(self):
        results = find_manifest_export_file_references(
            self.manifest,
            "FILE_SHARED"
        )

        self.assertEqual(
            results[0]["field"],
            "files[0].fileId"
        )

    def test_no_reference_returns_empty_list(self):
        results = find_manifest_export_file_references(
            self.manifest,
            "FILE_UNKNOWN"
        )

        self.assertEqual(results, [])

    def test_invalid_file_id_fails(self):
        with self.assertRaises(ValueError):
            find_manifest_export_file_references(
                self.manifest,
                ""
            )

    def test_invalid_manifest_root_fails(self):
        with self.assertRaises(TypeError):
            find_manifest_export_file_references(
                [],
                "FILE_001"
            )

    def test_invalid_export_record_fails(self):
        manifest = make_manifest()
        manifest["exports"] = [None]

        with self.assertRaises(ValueError):
            find_manifest_export_file_references(
                manifest,
                "FILE_001"
            )


class TestManifestExportValidator(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.manifest["exports"] = [make_export()]

    def test_valid_export_history(self):
        errors = validate_manifest_exports(self.manifest)

        self.assertEqual(errors, [])

    def test_non_dictionary_manifest_fails(self):
        errors = validate_manifest_exports([])

        self.assertTrue(errors)

    def test_missing_export_list_is_skipped(self):
        # Missing export sections are handled by ManifestValidator.
        errors = validate_manifest_exports({})

        self.assertEqual(errors, [])

    def test_non_dictionary_export_record_fails(self):
        self.manifest["exports"] = [None]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(errors)

    def test_missing_export_id_fails(self):
        del self.manifest["exports"][0]["exportId"]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(errors)

    def test_duplicate_export_ids_fail(self):
        self.manifest["exports"].append(
            make_export(export_id="EXP_001")
        )

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any("Duplicate exportId" in error for error in errors)
        )

    def test_unknown_version_reference_fails(self):
        self.manifest["exports"][0]["versionId"] = "VER_UNKNOWN"

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any("unknown versionId" in error for error in errors)
        )

    def test_missing_files_list_fails(self):
        del self.manifest["exports"][0]["files"]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(errors)

    def test_invalid_file_record_fails(self):
        self.manifest["exports"][0]["files"] = [None]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(errors)

    def test_missing_file_id_fails(self):
        self.manifest["exports"][0]["files"] = [
            {"path": "output/a.fbx"}
        ]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any("fileId" in error for error in errors)
        )

    def test_missing_file_path_fails(self):
        self.manifest["exports"][0]["files"] = [
            {"fileId": "FILE_001"}
        ]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any(".path" in error for error in errors)
        )

    def test_absolute_windows_path_fails(self):
        self.manifest["exports"][0]["files"][0]["path"] = (
            "C:\\Exports\\output.fbx"
        )

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any("safe relative path" in error for error in errors)
        )

    def test_parent_directory_traversal_fails(self):
        self.manifest["exports"][0]["files"][0]["path"] = (
            "07_Engine/../../outside/output.fbx"
        )

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any("safe relative path" in error for error in errors)
        )

    def test_duplicate_file_ids_fail(self):
        self.manifest["exports"][0]["files"] = [
            {
                "fileId": "FILE_001",
                "path": "output/a.fbx",
            },
            {
                "fileId": "FILE_001",
                "path": "output/b.fbx",
            },
        ]

        errors = validate_manifest_exports(self.manifest)

        self.assertTrue(
            any("duplicate fileId" in error for error in errors)
        )


if __name__ == "__main__":
    unittest.main()
