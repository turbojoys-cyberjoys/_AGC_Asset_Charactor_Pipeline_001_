
from pathlib import Path

from AssetDirectoryManager import create_character_asset_directories
from ManifestFactory import create_manifest
from ManifestIO import save_manifest


def initialize_character_asset(
    asset_root,
    asset_id=None,
    display_name="",
    asset_type="Character",
    character_type="Humanoid",
    art_style="",
    description="",
    pipeline_version="0.1.0",
    manifest_schema_version="1.0",
):
    """
    Initialize a new character asset.

    Creates the standard directory structure, generates an initial
    manifest, and saves it as CharacterManifest.json.

    Required identity fields:
        display_name: Non-empty character display name.
        art_style: Non-empty character art style.

    Returns:
        The created manifest dictionary.

    Raises:
        FileExistsError: If CharacterManifest.json already exists.
        TypeError: If a supplied argument has an invalid type.
        ValueError: If a required argument is empty or invalid.
    """

    # Validate the supplied asset root.
    if isinstance(asset_root, str):
        if not asset_root.strip():
            raise ValueError("Asset root must not be empty.")
    elif not isinstance(asset_root, Path):
        raise TypeError("Asset root must be a string or Path.")

    asset_root = Path(asset_root)

    # Check for an existing manifest before doing any initialization work.
    manifest_path = asset_root / "CharacterManifest.json"

    if manifest_path.exists():
        raise FileExistsError(
            "Character manifest already exists: {}".format(manifest_path)
        )

    # Construct the manifest first so invalid identity data cannot
    # leave behind a partially created asset directory structure.
    manifest = create_manifest(
        asset_id=asset_id,
        display_name=display_name,
        asset_type=asset_type,
        character_type=character_type,
        art_style=art_style,
        description=description,
        pipeline_version=pipeline_version,
        manifest_schema_version=manifest_schema_version,
    )

    # Create the standard character asset directory structure only
    # after the manifest input has passed factory validation.
    create_character_asset_directories(asset_root)

    # Save the initial manifest in the character asset root.
    save_manifest(manifest_path, manifest)

    return manifest
