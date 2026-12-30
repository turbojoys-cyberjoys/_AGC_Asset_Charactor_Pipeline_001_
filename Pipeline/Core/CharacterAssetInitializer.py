
from pathlib import Path

from AssetDirectoryManager import create_character_asset_directories
from ManifestFactory import create_manifest
from ManifestIO import save_manifest

from Pipeline.Core.AssetDefinition import AssetDefinition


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
    asset_definition=None,
):
    """
    Initialize a new character asset.

    Creates the standard directory structure, generates an initial
    manifest, and saves it as CharacterManifest.json.

    Identity can be supplied either through an AssetDefinition object
    or through the existing individual identity arguments.

    Args:
        asset_root: Directory where the character asset will be created.
        asset_definition: Optional immutable AssetDefinition instance.
        asset_id: Optional explicit asset identifier.
        display_name: Human-readable asset name.
        asset_type: General asset category.
        character_type: Character classification.
        art_style: Art style assigned to the asset.
        description: Optional asset description.
        pipeline_version: Pipeline version recorded in the manifest.
        manifest_schema_version: Manifest schema version.

    Returns:
        The created manifest dictionary.

    Raises:
        FileExistsError: If CharacterManifest.json already exists.
        TypeError: If a supplied argument has an invalid type.
        ValueError: If required identity data is empty or ambiguous.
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

    # Select exactly one source for the asset identity.
    if asset_definition is not None:

        # Ensure the supplied definition uses the expected model.
        if not isinstance(asset_definition, AssetDefinition):
            raise TypeError(
                "asset_definition must be an AssetDefinition instance."
            )

        # Prevent ambiguous combinations of definition and legacy inputs.
        has_legacy_identity_overrides = (
            asset_id is not None
            or display_name != ""
            or asset_type != "Character"
            or character_type != "Humanoid"
            or art_style != ""
            or description != ""
        )

        if has_legacy_identity_overrides:
            raise ValueError(
                "Do not combine asset_definition with individual "
                "identity arguments."
            )

        # Convert the immutable definition into factory-compatible values.
        manifest_kwargs = asset_definition.to_manifest_kwargs()

    else:

        # Preserve the existing individual-argument initialization path.
        manifest_kwargs = {
            "asset_id": asset_id,
            "display_name": display_name,
            "asset_type": asset_type,
            "character_type": character_type,
            "art_style": art_style,
            "description": description,
        }

    # Add manifest version settings independently of the identity source.
    manifest_kwargs["pipeline_version"] = pipeline_version
    manifest_kwargs["manifest_schema_version"] = manifest_schema_version

    # Construct the manifest first so invalid input cannot leave behind
    # a partially created asset directory structure.
    manifest = create_manifest(**manifest_kwargs)

    # Create the standard character asset directory structure only
    # after the manifest input has passed factory validation.
    create_character_asset_directories(asset_root)

    # Save the initial manifest in the character asset root.
    save_manifest(manifest_path, manifest)

    return manifest
