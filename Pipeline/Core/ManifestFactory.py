
from datetime import datetime, timezone
import uuid


def _get_current_timestamp():
    # Generate a UTC timestamp using ISO 8601 format.
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _generate_asset_id():
    # Generate a unique asset identifier when one is not supplied.
    return "CHR_" + uuid.uuid4().hex[:12].upper()


def create_manifest(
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
    Create a new character manifest with the standard pipeline structure.

    The returned manifest is an in-memory starting point.
    It is not automatically saved.

    Required identity fields:
        display_name: Non-empty character display name.
        art_style: Non-empty character art style.
    """

    # Generate a stable identifier when the caller does not provide one.
    if asset_id is None:
        asset_id = _generate_asset_id()

    # Validate the asset identifier.
    if not isinstance(asset_id, str) or not asset_id.strip():
        raise ValueError("asset_id must be a non-empty string.")

    # Validate the display name type and required value.
    if not isinstance(display_name, str):
        raise TypeError("display_name must be a string.")

    if not display_name.strip():
        raise ValueError("display_name must be a non-empty string.")

    # Validate the asset type.
    if not isinstance(asset_type, str) or not asset_type.strip():
        raise ValueError("asset_type must be a non-empty string.")

    # Validate the character type.
    if not isinstance(character_type, str) or not character_type.strip():
        raise ValueError("character_type must be a non-empty string.")

    # Validate the art style type and required value.
    if not isinstance(art_style, str):
        raise TypeError("art_style must be a string.")

    if not art_style.strip():
        raise ValueError("art_style must be a non-empty string.")

    # Validate the description.
    if not isinstance(description, str):
        raise TypeError("description must be a string.")

    # Validate the pipeline and manifest schema versions.
    if not isinstance(pipeline_version, str) or not pipeline_version.strip():
        raise ValueError("pipeline_version must be a non-empty string.")

    if not isinstance(manifest_schema_version, str) or not manifest_schema_version.strip():
        raise ValueError("manifest_schema_version must be a non-empty string.")

    # Generate one timestamp for the initial manifest metadata.
    timestamp = _get_current_timestamp()

    # Construct the initial manifest structure.
    manifest = {
        "metadata": {
            "manifestSchemaVersion": manifest_schema_version,
            "createdAt": timestamp,
            "updatedAt": timestamp,
            "pipelineVersion": pipeline_version,
        },

        "identity": {
            "assetId": asset_id,
            "displayName": display_name,
            "assetType": asset_type,
            "characterType": character_type,
            "artStyle": art_style,
            "description": description,
        },
        "profile": {},

        "assetVersioning": {
            "currentVersionId": None,
            "versions": [],
        },

        "files": [],

        "geometry": {
            "meshes": [],
        },

        "rig": {
            "skeletons": [],
            "meshBindings": [],
        },

        "animations": [],

        "materials": [],

        "textures": [],

        "targets": {},

        "exports": [],

        "production": {
            "status": "NotStarted",
            "currentStage": "Reference",
            "generationHistory": [],
            "processingHistory": [],
            "validationHistory": [],
            "approvalHistory": [],
        },
    }

    return manifest
