
import tempfile
import unittest
from pathlib import Path

from AssetDirectoryManager import (
    ASSET_DIRECTORY_STRUCTURE,
    create_character_asset_directories,
)


class TestAssetDirectoryManager(unittest.TestCase):

    def test_create_directories_returns_list(self):
        # Verify that directory creation returns a list of paths.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            result = create_character_asset_directories(asset_root)

            self.assertIsInstance(result, list)
            self.assertTrue(all(isinstance(path, Path) for path in result))

    def test_create_directories_creates_asset_root(self):
        # Verify that the character asset root is created.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            create_character_asset_directories(asset_root)

            self.assertTrue(asset_root.is_dir())

    def test_create_directories_creates_all_standard_directories(self):
        # Verify that all top-level asset directories are created.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            create_character_asset_directories(asset_root)

            for directory_name in ASSET_DIRECTORY_STRUCTURE:
                with self.subTest(directory=directory_name):
                    self.assertTrue(
                        (asset_root / directory_name).is_dir()
                    )

    def test_create_directories_creates_engine_subdirectories(self):
        # Verify that engine-specific directories are created.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            create_character_asset_directories(asset_root)

            self.assertTrue(
                (asset_root / "07_Engine" / "Unity").is_dir()
            )
            self.assertTrue(
                (asset_root / "07_Engine" / "Unreal").is_dir()
            )

    def test_create_directories_returns_all_paths(self):
        # Verify that the returned paths include the complete structure.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            result = create_character_asset_directories(asset_root)

            expected_count = (
                1 + len(ASSET_DIRECTORY_STRUCTURE)
                + sum(
                    len(children)
                    for children in ASSET_DIRECTORY_STRUCTURE.values()
                )
            )

            self.assertEqual(len(result), expected_count)
            self.assertIn(asset_root, result)
            self.assertIn(
                asset_root / "07_Engine" / "Unity",
                result,
            )

    def test_create_directories_supports_string_path(self):
        # Verify that a string path is accepted.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = str(Path(temp_dir) / "CHR_Warrior_001")

            result = create_character_asset_directories(asset_root)

            self.assertTrue(Path(asset_root).is_dir())
            self.assertEqual(result[0], Path(asset_root))

    def test_create_directories_supports_existing_directories(self):
        # Verify that repeated calls safely reuse existing directories.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            first_result = create_character_asset_directories(asset_root)
            second_result = create_character_asset_directories(asset_root)

            self.assertEqual(first_result, second_result)
            self.assertTrue(asset_root.is_dir())

    def test_create_directories_preserves_existing_files(self):
        # Verify that existing files inside the asset root are preserved.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"
            asset_root.mkdir()

            existing_file = asset_root / "notes.txt"
            existing_file.write_text("Existing content", encoding="utf-8")

            create_character_asset_directories(asset_root)

            self.assertTrue(existing_file.is_file())
            self.assertEqual(
                existing_file.read_text(encoding="utf-8"),
                "Existing content",
            )

    def test_create_directories_rejects_empty_path(self):
        # Verify that an empty string is rejected.
        with self.assertRaises(ValueError):
            create_character_asset_directories("")

    def test_create_directories_rejects_invalid_path_type(self):
        # Verify that unsupported path types are rejected.
        with self.assertRaises(TypeError):
            create_character_asset_directories(123)

    def test_create_directories_rejects_file_as_asset_root(self):
        # Verify that an existing file cannot be used as the asset root.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_file = Path(temp_dir) / "Character.txt"
            asset_file.write_text("Not a directory", encoding="utf-8")

            with self.assertRaises(ValueError):
                create_character_asset_directories(asset_file)


if __name__ == "__main__":
    unittest.main()
