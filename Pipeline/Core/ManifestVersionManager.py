
import uuid
from datetime import datetime, timezone

from ManifestLoader import (
    ManifestValidationError,
    validate_manifest_report,
)
from ManifestUpdater import update_manifest_timestamp


def _create_version_id():
    """Generate a unique manifest version identifier."""
    return "VER_" + uuid.uuid4().hex[:12].upper()


def _create_snapshot(manifest):
    """
    Capture the logical asset records referenced by a new version.

    The snapshot stores IDs rather than duplicating asset data.
    """

    # Collect file IDs from the central file registry.
    file_ids = [
        item["fileId"]
        for item in manifest["files"]
        if isinstance(item, dict) and isinstance(item.get("fileId"), str)
    ]

    # Collect logical mesh IDs from geometry.
    mesh_ids = [
        item["meshId"]
        for item in manifest["geometry"]["meshes"]
        if isinstance(item, dict) and isinstance(item.get("meshId"), str)
    ]

    # Collect skeleton IDs from the rig definition.
    skeleton_ids = [
        item["skeletonId"]
        for item in manifest["rig"]["skeletons"]
        if isinstance(item, dict) and isinstance(item.get("skeletonId"), str)
    ]

    # Collect animation IDs from animation records.
    animation_ids = [
        item["animationId"]
        for item in manifest["animations"]
        if isinstance(item, dict) and isinstance(item.get("animationId"), str)
    ]

    # Collect material IDs from material records.
    material_ids = [
        item["materialId"]
        for item in manifest["materials"]
        if isinstance(item, dict) and isinstance(item.get("materialId"), str)
    ]

    # Collect texture IDs from texture records.
    texture_ids = [
        item["textureId"]
        for item in manifest["textures"]
        if isinstance(item, dict) and isinstance(item.get("textureId"), str)
    ]

    return {
        "fileIds": file_ids,
        "meshIds": mesh_ids,
        "skeletonIds": skeleton_ids,
        "animationIds": animation_ids,
        "materialIds": material_ids,
        "textureIds": texture_ids,
    }


def create_manifest_version(manifest, change_type, description):
    """
    Create a new version entry in the character manifest.

    The first version has no parent. Every subsequent version
    references the previously current version.

    Args:
        manifest: In-memory character manifest dictionary.
        change_type: Description category for this version.
        description: Human-readable explanation of the changes.

    Returns:
        The newly created version record.

    Raises:
        TypeError: If an argument has an unsupported type.
        ValueError: If required arguments are empty.
        ManifestValidationError: If the existing manifest is invalid.
    """

    # Validate the version description arguments.
    if not isinstance(change_type, str):
        raise TypeError("Change type must be a string.")

    if not change_type.strip():
        raise ValueError("Change type must not be empty.")

    if not isinstance(description, str):
        raise TypeError("Description must be a string.")

    if not description.strip():
        raise ValueError("Description must not be empty.")

    # Validate the existing manifest before modifying version history.
    report = validate_manifest_report(manifest)

    if not report.is_valid:
        raise ManifestValidationError(
            report.errors,
            report,
        )

    # Read the existing version history.
    versioning = manifest["assetVersioning"]
    versions = versioning["versions"]
    parent_version_id = versioning["currentVersionId"]

    # Generate a unique identifier for the new version.
    existing_ids = {
        item["versionId"]
        for item in versions
    }

    version_id = _create_version_id()

    while version_id in existing_ids:
        version_id = _create_version_id()

    # Capture the current asset contents in the version snapshot.
    snapshot = _create_snapshot(manifest)

    # Generate a UTC timestamp for the new version.
    timestamp = (
        datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )

    # Construct the new immutable version record.
    version_record = {
        "versionId": version_id,
        "parentVersionId": parent_version_id,
        "createdAt": timestamp,
        "changeType": change_type.strip(),
        "description": description.strip(),
        "snapshot": snapshot,
    }

    # Append the new version and make it the current version.
    versions.append(version_record)
    versioning["currentVersionId"] = version_id

    # Update the manifest's general modification timestamp.
    update_manifest_timestamp(manifest)

    return version_record
