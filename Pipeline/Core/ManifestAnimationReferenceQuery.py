
def find_manifest_animation_references(manifest, animation_id):
    # Validate the requested logical animation identifier.
    if not isinstance(animation_id, str) or not animation_id.strip():
        raise ValueError("animation_id must be a non-empty string.")

    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    references = []

    # Inspect the versioning section.
    asset_versioning = manifest.get("assetVersioning", {})

    if not isinstance(asset_versioning, dict):
        raise ValueError("assetVersioning must be a dictionary.")

    versions = asset_versioning.get("versions", [])

    if not isinstance(versions, list):
        raise ValueError("assetVersioning.versions must be a list.")

    # Inspect each version snapshot for animation references.
    for version in versions:
        if not isinstance(version, dict):
            raise ValueError("Version record must be a dictionary.")

        version_id = version.get("versionId")

        if not isinstance(version_id, str) or not version_id.strip():
            raise ValueError("Version record requires a valid versionId.")

        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            raise ValueError("Version snapshot must be a dictionary.")

        animation_ids = snapshot.get("animationIds", [])

        if not isinstance(animation_ids, list):
            raise ValueError("Snapshot animationIds must be a list.")

        # Record a reference when the snapshot contains this animation ID.
        if animation_id in animation_ids:
            references.append({
                "section": "assetVersioning.versions.snapshot",
                "recordId": version_id,
                "field": "animationIds",
            })

    return references
