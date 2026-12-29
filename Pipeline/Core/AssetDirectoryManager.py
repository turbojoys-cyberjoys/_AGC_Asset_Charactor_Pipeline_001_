
from pathlib import Path


# Define the standard directory structure for a character asset.
# Nested entries are created relative to their parent directory.
ASSET_DIRECTORY_STRUCTURE = {
    "00_Reference": [],
    "01_Generation": [],
    "02_Source": [],
    "03_Working": [],
    "04_Rigging": [],
    "05_Animation": [],
    "06_Export": [],
    "07_Engine": [
        "Unity",
        "Unreal",
    ],
    "08_Reports": [],
}


def create_character_asset_directories(asset_root):
    """
    Create the standard directory structure for a character asset.

    Args:
        asset_root: Root directory of the character asset.

    Returns:
        A list of Path objects representing all created directories.

    Existing directories are preserved.
    Existing files are not overwritten.
    """

    # Validate the supplied asset root.
    if isinstance(asset_root, str):
        if not asset_root.strip():
            raise ValueError("Asset root must not be empty.")
    elif not isinstance(asset_root, Path):
        raise TypeError("Asset root must be a string or Path.")

    # Convert the supplied root into a Path object.
    asset_root = Path(asset_root)

    # Reject a path that already points to a file.
    if asset_root.exists() and not asset_root.is_dir():
        raise ValueError("Asset root must be a directory.")

    # Create the character asset root directory.
    asset_root.mkdir(parents=True, exist_ok=True)

    created_directories = [asset_root]

    # Create each standard asset directory.
    for directory_name, child_directories in (
        ASSET_DIRECTORY_STRUCTURE.items()
    ):
        directory_path = asset_root / directory_name

        # Create the main directory without removing existing contents.
        directory_path.mkdir(exist_ok=True)
        created_directories.append(directory_path)

        # Create any nested directories.
        for child_name in child_directories:
            child_path = directory_path / child_name
            child_path.mkdir(exist_ok=True)
            created_directories.append(child_path)

    return created_directories
