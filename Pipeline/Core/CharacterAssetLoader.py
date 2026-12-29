
from pathlib import Path

from ManifestLoader import load_and_validate_manifest


def open_character_asset(asset_root):
    """
    Open an existing character asset.

    Loads and validates CharacterManifest.json, including references
    to physical files under the character asset root.

    Args:
        asset_root: Root directory of the character asset.

    Returns:
        The validated manifest dictionary.

    Raises:
        TypeError: If the asset root has an unsupported type.
        ValueError: If the asset root is an empty string.
        ManifestLoadError: If the manifest cannot be loaded.
        ManifestValidationError: If manifest validation fails.
    """

    # Validate the supplied asset root.
    if isinstance(asset_root, str):
        if not asset_root.strip():
            raise ValueError("Asset root must not be empty.")
    elif not isinstance(asset_root, Path):
        raise TypeError("Asset root must be a string or Path.")

    # Resolve the asset root and its manifest location.
    asset_root = Path(asset_root)
    manifest_path = asset_root / "CharacterManifest.json"

    # Load the manifest and validate its structure, references,
    # production history, versioning, and physical file references.
    manifest = load_and_validate_manifest(
        manifest_path,
        asset_root=asset_root,
    )

    return manifest
