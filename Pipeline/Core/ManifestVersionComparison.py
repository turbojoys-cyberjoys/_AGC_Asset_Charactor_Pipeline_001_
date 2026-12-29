
"""
Manifest Version Comparison

Compares the logical asset snapshots stored in two manifest versions.
This module is read-only and does not modify the supplied manifest.
"""


# Map public comparison categories to their snapshot fields.
SNAPSHOT_CATEGORIES = {
    "files": "fileIds",
    "meshes": "meshIds",
    "skeletons": "skeletonIds",
    "animations": "animationIds",
    "materials": "materialIds",
    "textures": "textureIds",
}


def _get_version(manifest, version_id):
    """Find a version record by its version ID."""

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Validate the versioning section.
    asset_versioning = manifest.get("assetVersioning")
    if not isinstance(asset_versioning, dict):
        raise ValueError("Manifest assetVersioning must be a dictionary.")

    # Validate the version history collection.
    versions = asset_versioning.get("versions")
    if not isinstance(versions, list):
        raise ValueError("Manifest assetVersioning.versions must be a list.")

    # Locate the requested version.
    for version in versions:
        if not isinstance(version, dict):
            raise ValueError("Manifest version records must be dictionaries.")

        if version.get("versionId") == version_id:
            return version

    raise ValueError("Manifest version not found: {}".format(version_id))


def _get_snapshot_ids(version, snapshot_field):
    """Read and validate one ID collection from a version snapshot."""

    # Validate the snapshot object.
    snapshot = version.get("snapshot")
    if not isinstance(snapshot, dict):
        raise ValueError(
            "Version {} must contain a snapshot dictionary.".format(
                version.get("versionId")
            )
        )

    # Validate the requested snapshot collection.
    values = snapshot.get(snapshot_field)
    if not isinstance(values, list):
        raise ValueError(
            "Version {} snapshot.{} must be a list.".format(
                version.get("versionId"),
                snapshot_field,
            )
        )

    # Ensure every snapshot entry is a non-empty string.
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "Version {} snapshot.{} contains an invalid ID.".format(
                    version.get("versionId"),
                    snapshot_field,
                )
            )

    # Reject duplicate IDs rather than silently hiding malformed data.
    if len(values) != len(set(values)):
        raise ValueError(
            "Version {} snapshot.{} contains duplicate IDs.".format(
                version.get("versionId"),
                snapshot_field,
            )
        )

    return set(values)


def compare_manifest_versions(manifest, version_a_id, version_b_id):
    """
    Compare two manifest versions.

    The comparison direction is from version A to version B:
    - added: IDs present in B but absent from A
    - removed: IDs present in A but absent from B

    Returns a dictionary containing the version IDs and category results.
    """

    # Validate the requested version identifiers.
    if not isinstance(version_a_id, str) or not version_a_id.strip():
        raise ValueError("version_a_id must be a non-empty string.")

    if not isinstance(version_b_id, str) or not version_b_id.strip():
        raise ValueError("version_b_id must be a non-empty string.")

    # Retrieve both version records.
    version_a = _get_version(manifest, version_a_id)
    version_b = _get_version(manifest, version_b_id)

    # Compare each logical asset category independently.
    categories = {}

    for category, snapshot_field in SNAPSHOT_CATEGORIES.items():
        ids_a = _get_snapshot_ids(version_a, snapshot_field)
        ids_b = _get_snapshot_ids(version_b, snapshot_field)

        # Calculate changes in the A-to-B direction.
        categories[category] = {
            "added": sorted(ids_b - ids_a),
            "removed": sorted(ids_a - ids_b),
        }

    # Return a new result without modifying either version or the manifest.
    return {
        "versionAId": version_a_id,
        "versionBId": version_b_id,
        "categories": categories,
    }
