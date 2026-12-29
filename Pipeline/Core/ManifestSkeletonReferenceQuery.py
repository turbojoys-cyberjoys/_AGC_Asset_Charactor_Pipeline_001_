
def _validate_reference_list(
    records,
    section_name,
    reference_field,
    record_id_field,
    skeleton_id
):
    """
    Find references to a skeleton in a known list of manifest records.

    Each result identifies the containing section, record, and reference field.
    """

    # Ensure the known reference collection has the expected list structure.
    if not isinstance(records, list):
        raise ValueError("{} must be a list.".format(section_name))

    references = []

    # Inspect each record in the reference collection.
    for index, record in enumerate(records):

        # Reject malformed records rather than silently ignoring them.
        if not isinstance(record, dict):
            raise ValueError(
                "{}[{}] must be an object.".format(section_name, index)
            )

        # Read the skeleton reference from the current record.
        referenced_id = record.get(reference_field)

        # Validate a reference when the field is present.
        if reference_field in record:
            if not isinstance(referenced_id, str) or not referenced_id.strip():
                raise ValueError(
                    "{}[{}].{} must be a non-empty string.".format(
                        section_name,
                        index,
                        reference_field
                    )
                )

            # Record the location when it matches the requested skeleton.
            if referenced_id == skeleton_id:
                references.append({
                    "section": section_name,
                    "recordId": record.get(record_id_field),
                    "field": reference_field,
                })

    return references


def find_manifest_skeleton_references(manifest, skeleton_id):
    """
    Find all known manifest references to a skeleton.

    The function is read-only and returns reference locations as dictionaries
    containing section, recordId, and field.
    """

    # Validate the manifest root before inspecting its sections.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    # Validate the requested skeleton ID.
    if not isinstance(skeleton_id, str) or not skeleton_id.strip():
        raise ValueError("skeleton_id must be a non-empty string.")

    references = []

    # Inspect rig mesh bindings for references to the skeleton.
    rig = manifest.get("rig", {})

    if not isinstance(rig, dict):
        raise ValueError("rig must be an object.")

    mesh_bindings = rig.get("meshBindings", [])

    references.extend(
        _validate_reference_list(
            mesh_bindings,
            "rig.meshBindings",
            "skeletonId",
            "meshId",
            skeleton_id
        )
    )

    # Inspect animation records for references to the skeleton.
    animations = manifest.get("animations", [])

    references.extend(
        _validate_reference_list(
            animations,
            "animations",
            "skeletonId",
            "animationId",
            skeleton_id
        )
    )

    # Inspect version snapshots for references to the skeleton.
    asset_versioning = manifest.get("assetVersioning", {})

    if not isinstance(asset_versioning, dict):
        raise ValueError("assetVersioning must be an object.")

    versions = asset_versioning.get("versions", [])

    # Validate the version collection before examining its snapshots.
    if not isinstance(versions, list):
        raise ValueError("assetVersioning.versions must be a list.")

    for index, version in enumerate(versions):

        # Reject malformed version records.
        if not isinstance(version, dict):
            raise ValueError(
                "assetVersioning.versions[{}] must be an object.".format(
                    index
                )
            )

        # Validate each version snapshot.
        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            raise ValueError(
                "assetVersioning.versions[{}].snapshot must be an object.".format(
                    index
                )
            )

        skeleton_ids = snapshot.get("skeletonIds", [])

        # Validate the snapshot's skeleton reference collection.
        if not isinstance(skeleton_ids, list):
            raise ValueError(
                "assetVersioning.versions[{}].snapshot.skeletonIds must be a list.".format(
                    index
                )
            )

        # Validate each stored skeleton ID and record matching references.
        for skeleton_index, referenced_id in enumerate(skeleton_ids):

            if not isinstance(referenced_id, str) or not referenced_id.strip():
                raise ValueError(
                    "assetVersioning.versions[{}].snapshot.skeletonIds[{}] "
                    "must be a non-empty string.".format(
                        index,
                        skeleton_index
                    )
                )

            if referenced_id == skeleton_id:
                references.append({
                    "section": "assetVersioning.versions.snapshot",
                    "recordId": version.get("versionId"),
                    "field": "skeletonIds",
                })

    return references
