
from pathlib import Path

from ManifestIO import save_manifest
from ManifestLoader import (
    ManifestValidationError,
    validate_manifest_report,
)
from ManifestUpdater import update_manifest_timestamp


def save_character_asset(asset_root, manifest):
    """
    Validate and save an existing character asset manifest.

    The manifest is validated before its timestamp is updated or
    the manifest file is written.

    Args:
        asset_root: Root directory of the character asset.
        manifest: In-memory character manifest dictionary.

    Returns:
        The same manifest dictionary after a successful save.

    Raises:
        TypeError: If the asset root has an unsupported type.
        ValueError: If the asset root is an empty string.
        FileNotFoundError: If the asset root does not exist.
        NotADirectoryError: If the asset root is not a directory.
        ManifestValidationError: If manifest validation fails.
    """

    # Validate the supplied asset root.
    if isinstance(asset_root, str):
        if not asset_root.strip():
            raise ValueError("Asset root must not be empty.")
    elif not isinstance(asset_root, Path):
        raise TypeError("Asset root must be a string or Path.")

    # Resolve the asset root and confirm it is an existing directory.
    asset_root = Path(asset_root)

    if not asset_root.exists():
        raise FileNotFoundError(
            "Character asset directory does not exist: {}".format(
                asset_root
            )
        )

    if not asset_root.is_dir():
        raise NotADirectoryError(
            "Character asset root is not a directory: {}".format(
                asset_root
            )
        )

    # Validate the manifest, including physical file references.
    report = validate_manifest_report(
        manifest,
        asset_root=asset_root,
    )

    # Reject invalid manifests before modifying or saving them.
    if not report.is_valid:
        raise ManifestValidationError(
            report.errors,
            report,
        )

    # Update the manifest timestamp after successful validation.
    update_manifest_timestamp(manifest)

    # Save the validated manifest to its standard location.
    manifest_path = asset_root / "CharacterManifest.json"

    save_manifest(
        manifest_path,
        manifest,
    )

    # Return the same in-memory manifest after successful persistence.
    return manifest
