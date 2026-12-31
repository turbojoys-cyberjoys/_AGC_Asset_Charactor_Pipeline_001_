
"""Unit tests for the Unity engine adapter."""

import tempfile
import unittest
from pathlib import Path

from EngineAdapters.EngineAdapter import EngineAdapterError
from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from EngineAdapters.UnityAdapter import UnityAdapter


class TestUnityAdapter(unittest.TestCase):
    """Verify Unity export installation and path safety."""

    def setUp(self):
        # Create an isolated character asset root for each test.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_directory.name)

        self.source_root = self.test_root / "CharacterAsset"
        self.source_root.mkdir()

        # Create a Unity project with its required Assets directory.
        self.project_root = self.test_root / "UnityProject"
        (self.project_root / "Assets").mkdir(parents=True)

        # Prepare a representative Unity export directory.
        self.export_directory = (
            self.source_root / "06_Export" / "Unity"
        )
        self.export_directory.mkdir(parents=True)

        # Create an FBX file and a nested texture output.
        self.fbx_path = self.export_directory / "CHR_Test.fbx"
        self.fbx_path.write_bytes(b"test fbx data")

        self.texture_directory = self.export_directory / "Textures"
        self.texture_directory.mkdir()

        self.texture_path = (
            self.texture_directory / "TEX_Body_BaseColor.png"
        )
        self.texture_path.write_bytes(b"test texture data")

        # Use the current manifest export record structure.
        self.export_record = {
            "exportId": "EXP_UNITY_TEST",
            "engine": "Unity",
            "exportProfile": "Unity_Generic",
            "versionId": "VER_001",
            "status": "Completed",
            "files": [
                {
                    "fileId": "FILE_UNITY_FBX",
                    "path": "06_Export/Unity/CHR_Test.fbx",
                },
                {
                    "fileId": "FILE_UNITY_TEXTURE",
                    "path": (
                        "06_Export/Unity/Textures/"
                        "TEX_Body_BaseColor.png"
                    ),
                },
            ],
        }

        # Match the target record used by the shared adapter contract.
        self.target_record = {
            "enabled": True,
            "exportProfile": "Unity_Generic",
            "exportPath": "07_Engine/Unity",
        }

        # Configure a reusable Unity adapter instance.
        self.adapter = UnityAdapter(
            source_root=self.source_root,
            destination_path="Assets/Characters/CHR_Test",
        )

    def tearDown(self):
        # Remove the isolated test files and directories.
        self.temp_directory.cleanup()

    def test_imports_export_into_unity_assets(self):
        # Import the completed export through the shared public contract.
        result = self.adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        destination = (
            self.project_root
            / "Assets"
            / "Characters"
            / "CHR_Test"
        )

        self.assertIsInstance(result, EngineAdapterResult)
        self.assertEqual(result.engine, "Unity")
        self.assertEqual(result.export_id, "EXP_UNITY_TEST")
        self.assertEqual(result.status, "Completed")

        self.assertTrue(
            (destination / "CHR_Test.fbx").is_file()
        )
        self.assertTrue(
            (
                destination
                / "Textures"
                / "TEX_Body_BaseColor.png"
            ).is_file()
        )

        self.assertEqual(
            result.imported_file_paths,
            (
                "Assets/Characters/CHR_Test/CHR_Test.fbx",
                (
                    "Assets/Characters/CHR_Test/Textures/"
                    "TEX_Body_BaseColor.png"
                ),
            ),
        )

    def test_import_preserves_source_files(self):
        # Installing assets must not move or modify pipeline export files.
        self.adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertTrue(self.fbx_path.is_file())
        self.assertTrue(self.texture_path.is_file())

    def test_import_uses_configured_destination_path(self):
        # A different Unity project folder must be selectable by configuration.
        adapter = UnityAdapter(
            source_root=self.source_root,
            destination_path="Assets/GameContent/Characters",
        )

        adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertTrue(
            (
                self.project_root
                / "Assets"
                / "GameContent"
                / "Characters"
                / "CHR_Test.fbx"
            ).is_file()
        )

    def test_import_rejects_missing_source_root(self):
        # A missing character asset root must not create Unity output.
        adapter = UnityAdapter(
            source_root=self.test_root / "MissingCharacter",
        )

        with self.assertRaises(EngineAdapterError):
            adapter.import_export(
                self.export_record,
                self.target_record,
                self.project_root,
            )

    def test_import_rejects_missing_unity_project(self):
        # The destination must identify an existing Unity project directory.
        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                self.export_record,
                self.target_record,
                self.test_root / "MissingProject",
            )

    def test_import_rejects_project_without_assets_directory(self):
        # A valid Unity destination must contain its Assets folder.
        empty_project = self.test_root / "EmptyProject"
        empty_project.mkdir()

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                self.export_record,
                self.target_record,
                empty_project,
            )

    def test_import_rejects_missing_export_file(self):
        # Every registered export file must exist before installation starts.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_MISSING",
                "path": "06_Export/Unity/Missing.fbx",
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

        destination = (
            self.project_root / "Assets" / "Characters" / "CHR_Test"
        )
        self.assertFalse(destination.exists())

    def test_import_rejects_path_traversal(self):
        # Export references must never escape the character asset root.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_TRAVERSAL",
                "path": "../../Outside/Character.fbx",
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_import_rejects_absolute_export_path(self):
        # Absolute paths must not override the configured source root.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_ABSOLUTE",
                "path": str(self.fbx_path),
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_import_rejects_export_without_fbx(self):
        # The Unity export profile requires an FBX output.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_TEXTURE_ONLY",
                "path": (
                    "06_Export/Unity/Textures/"
                    "TEX_Body_BaseColor.png"
                ),
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_import_rejects_empty_export_file_list(self):
        # An empty export must not be reported as a successful import.
        export_record = dict(self.export_record)
        export_record["files"] = []

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_import_rejects_duplicate_source_paths(self):
        # Different file IDs must not cause the same source to be copied twice.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_DUPLICATE_A",
                "path": "06_Export/Unity/CHR_Test.fbx",
            },
            {
                "fileId": "FILE_DUPLICATE_B",
                "path": "06_Export/Unity/CHR_Test.fbx",
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_import_rejects_existing_destination_file(self):
        # Existing Unity assets must never be silently overwritten.
        destination = (
            self.project_root
            / "Assets"
            / "Characters"
            / "CHR_Test"
        )
        destination.mkdir(parents=True)

        existing_file = destination / "CHR_Test.fbx"
        existing_file.write_bytes(b"existing project asset")

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                self.export_record,
                self.target_record,
                self.project_root,
            )

        self.assertEqual(
            existing_file.read_bytes(),
            b"existing project asset",
        )

    def test_import_result_contains_project_relative_paths(self):
        # Result paths must be portable rather than machine-specific.
        result = self.adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        for imported_path in result.imported_file_paths:
            self.assertFalse(Path(imported_path).is_absolute())
            self.assertTrue(imported_path.startswith("Assets/"))

    def test_constructor_rejects_empty_source_root(self):
        # The source root must be explicitly configured.
        with self.assertRaises(ValueError):
            UnityAdapter(source_root="")

    def test_constructor_rejects_destination_outside_assets(self):
        # Unity destinations must remain under the Assets directory.
        with self.assertRaises(ValueError):
            UnityAdapter(
                source_root=self.source_root,
                destination_path="Packages/Characters",
            )

    def test_constructor_rejects_destination_traversal(self):
        # Configured destinations must not escape the Unity project.
        with self.assertRaises(ValueError):
            UnityAdapter(
                source_root=self.source_root,
                destination_path="Assets/../../Outside",
            )

    def test_constructor_rejects_absolute_destination(self):
        # Absolute destinations would bypass the selected Unity project.
        with self.assertRaises(ValueError):
            UnityAdapter(
                source_root=self.source_root,
                destination_path=str(self.test_root / "Outside"),
            )


if __name__ == "__main__":
    unittest.main()
