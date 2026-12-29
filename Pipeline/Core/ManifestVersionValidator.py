
"""Validation of manifest asset-version history."""

from datetime import datetime


SNAPSHOT_ID_FIELDS = (
    "fileIds",
    "meshIds",
    "skeletonIds",
    "animationIds",
    "materialIds",
    "textureIds",
)


def _is_non_empty_string(value):
    return isinstance(value, str) and bool(value.strip())


def _is_valid_timestamp(value):
    if not _is_non_empty_string(value):
        return False

    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate_manifest_versions(manifest):
    """Return errors found in assetVersioning.

    Structural validation is responsible for checking that
    assetVersioning exists and is an object.

    An empty dictionary is accepted as an uninitialized
    version history.
    """

    errors = []

    # Avoid duplicating structural validation errors.
    if not isinstance(manifest, dict):
        return errors

    versioning = manifest.get("assetVersioning")

    if not isinstance(versioning, dict):
        return errors

    # Allow manifests that have not started version tracking yet.
    if not versioning:
        return errors

    current_version_id = versioning.get("currentVersionId")
    versions = versioning.get("versions")
	
	# Accept the factory's initial state before the first version is created.
    if current_version_id is None and versions == []:
        return errors

    if not _is_non_empty_string(current_version_id):
        errors.append(
            "assetVersioning.currentVersionId must be a non-empty string."
        )

    if not isinstance(versions, list):
        errors.append(
            "assetVersioning.versions must be an array."
        )
        return errors

    if not versions:
        errors.append(
            "assetVersioning.versions must not be empty when versioning is initialized."
        )
        return errors

    versions_by_id = {}

    # First pass: validate individual version records and collect IDs.
    for index, version in enumerate(versions):
        location = f"assetVersioning.versions[{index}]"

        if not isinstance(version, dict):
            errors.append(f"{location} must be an object.")
            continue

        version_id = version.get("versionId")

        if not _is_non_empty_string(version_id):
            errors.append(
                f"{location}.versionId must be a non-empty string."
            )
        elif version_id in versions_by_id:
            errors.append(
                f"Duplicate versionId '{version_id}'."
            )
        else:
            versions_by_id[version_id] = version

        parent_id = version.get("parentVersionId")

        if parent_id is not None and not _is_non_empty_string(parent_id):
            errors.append(
                f"{location}.parentVersionId must be a non-empty string or null."
            )

        if not _is_valid_timestamp(version.get("createdAt")):
            errors.append(
                f"{location}.createdAt must be a valid ISO 8601 timestamp."
            )

        if not _is_non_empty_string(version.get("changeType")):
            errors.append(
                f"{location}.changeType must be a non-empty string."
            )

        if not _is_non_empty_string(version.get("description")):
            errors.append(
                f"{location}.description must be a non-empty string."
            )

        snapshot = version.get("snapshot")

        if not isinstance(snapshot, dict):
            errors.append(
                f"{location}.snapshot must be an object."
            )
            continue

        for field in SNAPSHOT_ID_FIELDS:
            if field not in snapshot:
                continue

            values = snapshot[field]

            if not isinstance(values, list):
                errors.append(
                    f"{location}.snapshot.{field} must be an array."
                )
                continue

            seen = set()

            for value_index, value in enumerate(values):
                if not _is_non_empty_string(value):
                    errors.append(
                        f"{location}.snapshot.{field}[{value_index}] "
                        "must be a non-empty string."
                    )
                elif value in seen:
                    errors.append(
                        f"{location}.snapshot.{field} contains duplicate ID "
                        f"'{value}'."
                    )
                else:
                    seen.add(value)

    # Check the current version reference.
    if (
        _is_non_empty_string(current_version_id)
        and current_version_id not in versions_by_id
    ):
        errors.append(
            f"currentVersionId '{current_version_id}' "
            "does not reference an existing version."
        )

    # Check parent references and self-parenting.
    for version_id, version in versions_by_id.items():
        parent_id = version.get("parentVersionId")

        # Invalid parent ID types were already reported above.
        # Skip them here to avoid invalid dictionary lookups.
        if not _is_non_empty_string(parent_id):
            continue

        if parent_id == version_id:
            errors.append(
                f"Version '{version_id}' cannot be its own parent."
            )
        elif parent_id not in versions_by_id:
            errors.append(
                f"Version '{version_id}' references unknown parent "
                f"'{parent_id}'."
            )

    # Detect cycles in parent relationships.
    reported_cycles = set()

    for start_id in versions_by_id:
        visited = set()
        current_id = start_id

        while current_id in versions_by_id:
            if current_id in visited:
                cycle_id = current_id

                if cycle_id not in reported_cycles:
                    errors.append(
                        f"Version parent relationship contains a cycle "
                        f"involving '{cycle_id}'."
                    )
                    reported_cycles.add(cycle_id)

                break

            visited.add(current_id)
            parent_id = versions_by_id[current_id].get("parentVersionId")

            if not _is_non_empty_string(parent_id):
                break

            current_id = parent_id

    return errors
