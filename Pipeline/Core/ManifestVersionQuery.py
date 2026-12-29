
def get_current_version(manifest):
    """
    Return the current version record.

    Returns None when the asset has not been versioned.
    """

    # Validate the manifest root.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Retrieve the versioning section.
    versioning = manifest.get("assetVersioning")

    if not isinstance(versioning, dict):
        raise ValueError("Manifest assetVersioning must be an object.")

    # Retrieve the current version identifier and version records.
    current_version_id = versioning.get("currentVersionId")
    versions = versioning.get("versions")

    if current_version_id is None:
        return None

    if not isinstance(versions, list):
        raise ValueError("Manifest versions must be a list.")

    # Find and return the current version record.
    for version in versions:
        if (
            isinstance(version, dict)
            and version.get("versionId") == current_version_id
        ):
            return version

    raise ValueError(
        "Current version ID does not reference an existing version."
    )


def get_version_by_id(manifest, version_id):
    """
    Find and return a version record by its identifier.

    Returns None if the requested version does not exist.
    """

    # Validate the supplied manifest.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Validate the requested version identifier.
    if not isinstance(version_id, str):
        raise TypeError("Version ID must be a string.")

    if not version_id.strip():
        raise ValueError("Version ID must not be empty.")

    # Retrieve and validate the version history.
    versioning = manifest.get("assetVersioning")

    if not isinstance(versioning, dict):
        raise ValueError("Manifest assetVersioning must be an object.")

    versions = versioning.get("versions")

    if not isinstance(versions, list):
        raise ValueError("Manifest versions must be a list.")

    # Search the version history for the requested identifier.
    for version in versions:
        if (
            isinstance(version, dict)
            and version.get("versionId") == version_id
        ):
            return version

    return None


def list_manifest_versions(manifest):
    """
    Return all version records in chronological order.

    The original manifest history is not modified.
    """

    # Validate the supplied manifest.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Retrieve and validate the version history.
    versioning = manifest.get("assetVersioning")

    if not isinstance(versioning, dict):
        raise ValueError("Manifest assetVersioning must be an object.")

    versions = versioning.get("versions")

    if not isinstance(versions, list):
        raise ValueError("Manifest versions must be a list.")

    # Return a sorted copy rather than modifying the original list.
    return sorted(
        versions,
        key=lambda version: (
            version.get("createdAt", "")
            if isinstance(version, dict)
            else ""
        ),
    )


def get_parent_version(manifest, version_id):
    """
    Return the direct parent of a specified version.

    Returns None when the version has no parent.
    """

    # Find the requested version.
    version = get_version_by_id(manifest, version_id)

    if version is None:
        return None

    # Retrieve the parent version identifier.
    parent_version_id = version.get("parentVersionId")

    if parent_version_id is None:
        return None

    # Resolve and return the parent version record.
    return get_version_by_id(manifest, parent_version_id)


def get_version_history_chain(manifest, version_id):
    """
    Return a version and its ancestors, newest to oldest.

    The requested version is the first entry in the returned list.
    """

    # Validate the supplied manifest.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Validate the requested version identifier.
    if not isinstance(version_id, str):
        raise TypeError("Version ID must be a string.")

    if not version_id.strip():
        raise ValueError("Version ID must not be empty.")

    # Retrieve the requested starting version.
    current_version = get_version_by_id(manifest, version_id)

    if current_version is None:
        return []

    history = []
    visited_ids = set()

    # Follow parent references until reaching the initial version.
    while current_version is not None:
        current_id = current_version.get("versionId")

        # Prevent an infinite loop if malformed history contains a cycle.
        if current_id in visited_ids:
            raise ValueError("Version history contains a cycle.")

        visited_ids.add(current_id)
        history.append(current_version)

        parent_id = current_version.get("parentVersionId")

        if parent_id is None:
            break

        # Resolve the parent record.
        current_version = get_version_by_id(
            manifest,
            parent_id,
        )

        if current_version is None:
            raise ValueError(
                "Version history contains an unresolved parent reference."
            )

    return history
